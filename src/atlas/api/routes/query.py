"""
POST /query — full RAG pipeline with optional streaming.

Design rationale:
    Two response modes share one endpoint path, distinguished by query.stream:

    Non-streaming: run the full pipeline (router → retrieval → grading →
    generation → faithfulness), cache the response, return QueryResponse JSON.
    Stage timings are recorded with perf_counter() at each await boundary so
    they reflect actual wall-clock latency including any event-loop wait time.

    Streaming: call AnswerGenerator.stream() directly and return a
    StreamingResponse with media_type="text/event-stream", yielding SSE-format
    events. The final event carries citation metadata as a JSON payload so
    clients can render the reference list without a second request. The
    faithfulness check runs after the answer is delivered and arrives as a
    separate `verdict` event.

    Cache integration: an entry is keyed by namespace *and* lower-cased query,
    so the same question put to two corpora gets two answers, and an ingest can
    drop one corpus's entries without touching another's. On a cache
    hit we short-circuit the entire pipeline and return in <1ms. Cache misses
    run the full pipeline; on completion the result is serialised and cached.

    Both modes use the cache, as of 2026-11-03. Streaming did not, on the
    stated grounds that caching a stream means buffering it and buffering
    defeats streaming. Both halves of that were wrong. This path already
    buffers the whole answer — `full_answer` is built to map citations and
    again to check faithfulness — so the entry costs a `json.dumps` and no
    added latency. And the console streams by default, so the exemption did
    not spare the cache a narrow case: it meant no real query ever read or
    wrote it. The first outside user's session recorded zero cache hits across
    five queries, which reads as a broken cache and was a cache nothing asked.
    A finished stream is now stored in the same `QueryResponse` shape the
    non-streaming path stores, so one entry serves either mode, and a hit is
    replayed as a synthetic stream by `_replay_stream` — same event sequence,
    no model calls, ~0.1s instead of ~8s, and free.

    Token tracking: the request runs inside a `usage_scope()`, so every
    model call it makes is counted where it is made — router, decomposer,
    grader, generator, faithfulness checker, and the query embedding. Until
    2026-09-28 this read the generation response alone and this docstring
    called the rest "a known gap". It was not only a reporting gap: the same
    figure is what `spend.add()` charges the daily cap, so the cap was letting
    through roughly twice the spend it was set to. The generation call is the
    largest single item, which is why the shortfall looked plausible for as
    long as it did.

    Scoping is per request and not a delta on a lifetime counter, because the
    providers are process-wide singletons and two concurrent requests would
    otherwise be charged each other's tokens.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse

from atlas.access import readable, reader_access
from atlas.api import audit, funnel, self_serve, sheet_budget, tenancy
from atlas.api.authz import authorize
from atlas.api.background import spawn
from atlas.api.budget import BudgetExceeded, SpendMeter, seconds_until_utc_midnight
from atlas.api.cache import QueryCache
from atlas.api.dependencies import AppState, get_app_state, get_cache, get_registry
from atlas.api.middleware.metrics_mw import COST_USD, TOKEN_USAGE
from atlas.api.reuse import EvidenceReuse, Probe
from atlas.api.schemas import (
    CitationResponse,
    EvidenceResponse,
    QueryRequest,
    QueryResponse,
    StageTimings,
    TokenUsage,
)
from atlas.api.sheets import bring_keyword_copy_up_to_date, sheet_version
from atlas.cost import estimate_usage_cost
from atlas.ingestion.hashing import hash_text
from atlas.orchestration.generator import is_non_answer
from atlas.orchestration.pipeline import (
    EvidenceChunk,
    PipelineResult,
    RAGPipeline,
    RetrievalPass,
)
from atlas.retry_policy import is_credit_exhausted
from atlas.usage import UsageMeter, counted, usage_scope

logger = structlog.get_logger(__name__)
router = APIRouter()


# ── Helpers ───────────────────────────────────────────────────────────────────

# Enough to recognise the passage; the full chunk is one click away.
_EXCERPT_CHARS = 320

# Hoisted out of the streaming branch because it is now sent in an event *and*
# stored as a cache entry's `answer`. Inline in both places, the two would
# drift, and a refusal replayed from cache would not match the one a live
# refusal sends.
_OUT_OF_SCOPE_ANSWER = (
    "This question appears to be outside the scope of the knowledge base. "
    "Please ask a question related to the available documentation."
)


def _evidence_response(
    evidence: list[EvidenceChunk],
    citation_by_chunk: dict[str, int],
) -> list[EvidenceResponse]:
    out = []
    for item in evidence:
        chunk = item.chunk
        meta = chunk.metadata
        excerpt = chunk.content.strip()
        if len(excerpt) > _EXCERPT_CHARS:
            excerpt = excerpt[:_EXCERPT_CHARS].rstrip() + "…"
        out.append(EvidenceResponse(
            chunk_id=chunk.chunk_id,
            source=meta.source,
            chunk_index=meta.chunk_index,
            start_char=meta.start_char,
            end_char=meta.end_char,
            page_number=meta.page_number,
            excerpt=excerpt,
            scores={k: round(v, 4) for k, v in item.scores.items()},
            selected=item.selected,
            citation=citation_by_chunk.get(chunk.chunk_id),
        ))
    return out


# The grader judges this many passages; two questions that agree on them are
# candidates for one shared answer (S1 of docs/company-scale.md).
_EVIDENCE_TOP = 5

# ── Cached answers and document permissions (E2.2) ────────────────────────────
#
# Two locks, so neither has to be perfect alone (docs/e2-permissions.md §3.4):
#
# 1. The key. An answer is stored under the caller's tokens *that this sheet
#    uses* — its tokens intersected with every token on the sheet's passages.
#    Two people who can read exactly the same passages retrieve the same
#    ones, so they share answers (on the demo every visitor holds just
#    `all`, and the hit rate is what it was); anyone else misses.
# 2. The check. The entry also stores the access list of every passage the
#    answer was built from, and a hit is served only if the asker may read
#    all of them. This catches the case lock 1 cannot see: this server's
#    keyword index is a copy of Qdrant and may lag a document another server
#    just added with a narrower list. An entry from before E2 has no lists
#    and is never served.
_EVIDENCE_ACL = "evidence_acl"


def _cache_access(access: frozenset[str] | None, sparse: Any) -> frozenset[str] | None:
    """Lock 1: the tokens that decide what this caller can retrieve here."""
    if access is None or sparse is None:
        return access
    sheet: frozenset[str] = sparse.acl_tokens()
    return access & sheet


async def _reusable(cache: QueryCache, query: str, cache_key: str,
                    cache_access: frozenset[str] | None,
                    access: frozenset[str] | None, version: str) -> dict[str, Any] | None:
    """A cached answer this caller may be shown, or None (lock 2)."""
    payload = await cache.get(query, cache_key, cache_access, version)
    if payload is None or access is None:
        return payload
    lists = payload.get(_EVIDENCE_ACL)
    if lists is None or not all(readable(acl, access) for acl in lists):
        logger.info("query_cache_withheld", reason="no_lists" if lists is None else "access")
        return None
    return payload


def _evidence_fields(chunk_ids: list[str]) -> dict[str, Any]:
    """Which passages an answer read, as IDs and an order-free fingerprint of
    the top five. IDs only, never text, so the line stays safe to keep."""
    return {
        "evidence_ids": chunk_ids,
        "evidence_fp": hash_text("|".join(sorted(chunk_ids[:_EVIDENCE_TOP])))
        if chunk_ids else None,
    }


@dataclass
class _Probed:
    """The search evidence reuse ran first, kept so a miss does not search twice."""

    reuse: EvidenceReuse
    probe: Probe
    retrieval: RetrievalPass
    ms: float


async def _try_reuse(reuse: EvidenceReuse | None, pipeline: RAGPipeline, query: str,
                     sheet: str, version: str, access: frozenset[str] | None,
                     usage: UsageMeter) -> tuple[dict[str, Any] | None, _Probed | None]:
    """A stored answer to a reworded question (E2.5), and the search behind
    the decision. (None, None) while reuse is off."""
    if reuse is None:
        return None, None
    t0 = time.perf_counter()
    retrieval = await counted(usage, pipeline._retrieve_all([query], query))
    ms = round((time.perf_counter() - t0) * 1000, 1)
    probe = await counted(usage, reuse.probe(query, [c.chunk_id for c in retrieval.chunks]))
    hit = await counted(usage, reuse.find(sheet, version, query, probe, access))
    return hit, _Probed(reuse, probe, retrieval, ms)


def _remember(probed: _Probed | None, sheet: str, version: str, query: str,
              payload: dict[str, Any]) -> None:
    """Offer a fresh answer to evidence reuse: only a checked, faithful one."""
    if probed is None or payload.get("is_faithful") is not True \
            or payload.get("classification") == "out_of_scope":
        return
    probed.reuse.remember(sheet, version, query, probed.probe,
                          payload.get(_EVIDENCE_ACL) or [], payload)


def _stage_timings(stage_ms: dict[str, float], total_ms: float) -> StageTimings:
    return StageTimings(
        routing_ms=stage_ms.get("routing"),
        decompose_ms=stage_ms.get("decompose"),
        hyde_ms=stage_ms.get("hyde"),
        retrieval_ms=stage_ms.get("retrieval"),
        grading_ms=stage_ms.get("grading"),
        generation_ms=stage_ms.get("generation"),
        faithfulness_ms=stage_ms.get("faithfulness"),
        total_ms=round(total_ms, 1),
    )


def _build_response(
    result: PipelineResult,
    timings: StageTimings,
    usage: UsageMeter,
    cached: bool = False,
) -> QueryResponse:
    citations = []
    citation_by_chunk: dict[str, int] = {}
    if result.generation:
        for num, ref in sorted(result.generation.citations.items()):
            citations.append(CitationResponse(
                number=num,
                chunk_id=ref.chunk_id,
                source=ref.source,
                page_number=ref.page_number,
            ))
            citation_by_chunk[ref.chunk_id] = num

    by_model = usage.by_model
    # Embedding tokens land in prompt_tokens: an embedding has no completion,
    # and the flat schema has nowhere else to put them. The per-model split
    # that pricing needs is kept inside the meter, where `kind` survives.
    prompt_tokens = sum(u.prompt_tokens for u in by_model.values())
    completion_tokens = sum(u.completion_tokens for u in by_model.values())

    token_usage = TokenUsage(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
        estimated_cost_usd=estimate_usage_cost(by_model),
    )

    return QueryResponse(
        query=result.query,
        answer=result.answer,
        classification=result.classification,
        citations=citations,
        is_faithful=result.is_faithful,
        faithfulness_score=result.faithfulness.score if result.faithfulness else None,
        retrieved_chunk_ids=[c.chunk_id for c in result.retrieved_chunks],
        timings=timings,
        token_usage=token_usage,
        grader_retries=result.grader_retries,
        cached=cached,
        sub_queries=list(result.sub_queries),
        grader_score=result.grader_score,
        unsupported_claims=(
            list(result.faithfulness.unsupported_claims) if result.faithfulness else []
        ),
        evidence=_evidence_response(result.evidence, citation_by_chunk),
        hypotheses=list(result.hypotheses),
        coverage_score=result.coverage.score if result.coverage else None,
        coverage_missing=list(result.coverage.missing) if result.coverage else [],
        coverage_partial=list(result.coverage.partial) if result.coverage else [],
    )


async def _charge(
    usage: UsageMeter,
    spend: SpendMeter | None,
    *,
    api_key_id: str | None,
    namespace: str,
    latency_ms: float,
) -> float:
    """Record one request's spend everywhere it has to be recorded.

    Four sinks, and until 2026-10-23 only the first of them was reached from
    the streaming path:

      * `spend` — the daily cap, which decides whether the next request is
        served at all
      * `COST_USD` / `TOKEN_USAGE` — the Prometheus counters `/metrics`
        exposes
      * `log_usage` — the per-key Firestore counters, which are what
        `cost / query` in BUDGET.md is computed from

    A streamed query therefore charged the cap correctly and then vanished
    from every figure derived from the other three. Nothing looked wrong,
    because the one sink that would have made money go missing was the one
    that worked; the symptom was a cost-per-query mean quietly computed over
    the non-streaming subset. There was exactly one streamed query in the
    first 90 days, so the error was invisible — and the console is the
    streaming client, so it would not have stayed that way.

    They live in one function now because keeping four sinks in step across
    two call paths by hand is what failed; a second caller that forgets one
    of them has to forget all four.
    """
    if not usage:
        return 0.0
    cost = estimate_usage_cost(usage.by_model)
    for model, entry in usage.by_model.items():
        TOKEN_USAGE.labels(model=model, type="prompt").inc(entry.prompt_tokens)
        if entry.completion_tokens:
            TOKEN_USAGE.labels(model=model, type="completion").inc(entry.completion_tokens)
    COST_USD.inc(cost)
    if spend is not None:
        await spend.add(cost)
    if api_key_id is not None:
        from atlas.api import auth as _auth  # noqa: PLC0415 — circular at module scope

        spawn(
            _auth.log_usage(
                api_key_id=api_key_id,
                namespace=namespace,
                prompt_tokens=sum(u.prompt_tokens for u in usage.by_model.values()),
                completion_tokens=sum(u.completion_tokens for u in usage.by_model.values()),
                latency_ms=latency_ms,
                cache_hit=False,
            ),
            name="log_usage",
        )
    return cost


@dataclass
class _StreamCapture:
    """What a stream remembers about itself, so a finished one can be cached.

    The streaming path never built a `PipelineResult`, which is what
    `_build_response` turns into the cacheable payload — the stages are run
    one at a time here so each can be announced as it lands. Rather than
    assemble a fake result, each stage records what it produced into this, and
    `_cache_entry` turns it into the same `QueryResponse` the non-streaming
    path caches. Shape parity is the point: an entry written by a streamed
    query has to serve a non-streamed one, and `QueryResponse.model_validate`
    on the way out would reject anything less.

    `complete` is the one field that is not data. Only a run that reached the
    end sets it, so a stream that threw at generation, or whose judge fell
    over, is not written — a half-written answer in the cache is worse than no
    cache, and an answer stored with a null verdict because the checker
    glitched would keep saying "unchecked" for the whole TTL. The
    non-streaming path has the same property for free: a pipeline that raises
    never reaches `cache.set`.
    """

    query: str = ""
    complete: bool = False
    answer: str = ""
    classification: str = ""
    sub_queries: list[str] = field(default_factory=list)
    citations: list[dict[str, Any]] = field(default_factory=list)
    retrieved_chunk_ids: list[str] = field(default_factory=list)
    # The access list of each retrieved passage (E2), stored beside the entry
    # so a later hit can check the asker may read all of them.
    evidence_acl: list[list[str]] = field(default_factory=list)
    evidence: list[EvidenceResponse] = field(default_factory=list)
    grader_score: float | None = None
    is_faithful: bool | None = None
    faithfulness_score: float | None = None
    unsupported_claims: list[str] = field(default_factory=list)
    coverage_score: float | None = None
    coverage_missing: list[str] = field(default_factory=list)
    coverage_partial: list[str] = field(default_factory=list)
    stage_ms: dict[str, float] = field(default_factory=dict)


def _cache_entry(
    capture: _StreamCapture, usage: UsageMeter, total_ms: float
) -> dict[str, Any]:
    """Turn a finished stream into the payload the cache stores.

    Built through `QueryResponse` rather than as a hand-written dict so the
    entry is validated at write time, where the stack trace points at the
    stage that filled the field in. A dict assembled by hand passes
    `json.dumps` and fails `model_validate` an hour later, on a cache *hit*,
    in a request that has nothing to do with the one that wrote it.

    `grader_retries` is 0 and `hypotheses` empty because this path runs
    neither — no grader retry loop, no HyDE. Stated rather than omitted: the
    defaults would supply the same values, but silently, and a reader
    comparing a streamed entry with a non-streamed one needs to know these are
    facts about the path and not fields nobody filled in.
    """
    by_model = usage.by_model
    prompt_tokens = sum(u.prompt_tokens for u in by_model.values())
    completion_tokens = sum(u.completion_tokens for u in by_model.values())
    return QueryResponse(
        query=capture.query,
        answer=capture.answer,
        classification=capture.classification,
        citations=[CitationResponse(**c) for c in capture.citations],
        is_faithful=capture.is_faithful,
        faithfulness_score=capture.faithfulness_score,
        retrieved_chunk_ids=capture.retrieved_chunk_ids,
        timings=_stage_timings(capture.stage_ms, total_ms),
        token_usage=TokenUsage(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            estimated_cost_usd=estimate_usage_cost(by_model),
        ),
        grader_retries=0,
        cached=False,
        sub_queries=capture.sub_queries,
        grader_score=capture.grader_score,
        unsupported_claims=capture.unsupported_claims,
        evidence=capture.evidence,
        hypotheses=[],
        coverage_score=capture.coverage_score,
        coverage_missing=capture.coverage_missing,
        coverage_partial=capture.coverage_partial,
    ).model_dump()


async def _replay_stream(payload: dict[str, Any]) -> AsyncIterator[str]:
    """Replay a cached answer as a stream, so a hit costs nothing and renders.

    A cache hit on this path could have returned the answer in one event, but
    then a repeated question would lose the stage strip, the evidence trail
    and the verdict badge — every part of the console that exists to show how
    the answer was reached. The reader would see a trust instrument that goes
    blank on the second ask. So a hit emits the same event sequence a live run
    does, from stored values, and the client needs no branch for it.

    Two deliberate departures from a live run. The stage timings are the
    original run's, not this replay's, because they describe how the answer
    was produced and a row of zeros would describe nothing; the client's own
    total is measured locally and correctly shows ~0.1s. And `done` still
    carries `is_faithful: null` with the verdict following in its own event,
    even though both are known here — one contract for live and replayed
    streams is worth more than saving an event.

    `grading` omits `sufficient`: a `QueryResponse` does not store it, and the
    console only renders that field when it is explicitly false, so leaving it
    out loses nothing and inventing it would assert something unrecorded.
    """
    def _evt(data: dict[str, Any]) -> str:
        return f"data: {json.dumps(data)}\n\n"

    timings = payload.get("timings") or {}
    classification = payload.get("classification") or "simple"

    yield _evt({"type": "stage", "name": "routing", "status": "start"})
    yield _evt({"type": "stage", "name": "routing", "status": "done",
                "classification": classification, "ms": timings.get("routing_ms")})

    if classification == "out_of_scope":
        yield _evt({"type": "done", "classification": "out_of_scope",
                    "answer": payload.get("answer") or _OUT_OF_SCOPE_ANSWER,
                    "citations": [], "is_faithful": None,
                    "verdict_pending": False, "cached": True})
        yield "data: [DONE]\n\n"
        return

    sub_queries = payload.get("sub_queries") or []
    if len(sub_queries) > 1:
        yield _evt({"type": "stage", "name": "decompose", "status": "start"})
        yield _evt({"type": "stage", "name": "decompose", "status": "done",
                    "sub_queries": len(sub_queries),
                    "ms": timings.get("decompose_ms")})

    yield _evt({"type": "stage", "name": "retrieval", "status": "start"})
    yield _evt({"type": "stage", "name": "retrieval", "status": "done",
                "chunks": len(payload.get("retrieved_chunk_ids") or []),
                "ms": timings.get("retrieval_ms"),
                "evidence": payload.get("evidence") or []})

    yield _evt({"type": "stage", "name": "grading", "status": "start"})
    yield _evt({"type": "stage", "name": "grading", "status": "done",
                "score": payload.get("grader_score"),
                "ms": timings.get("grading_ms")})

    yield _evt({"type": "stage", "name": "generation", "status": "start"})
    # One delta, not a re-typed answer. The typing effect exists because the
    # tokens arrive that way; faking it here would spend the latency the cache
    # just saved in order to look like the slow path.
    yield _evt({"type": "delta", "text": payload.get("answer") or ""})

    has_verdict = (
        payload.get("is_faithful") is not None
        or payload.get("faithfulness_score") is not None
    )
    yield _evt({"type": "done", "classification": classification,
                "citations": payload.get("citations") or [],
                "is_faithful": None, "verdict_pending": has_verdict,
                "cached": True})
    if has_verdict:
        # Stored only when the faithfulness check ran, so it travels with the
        # verdict here as it does live.
        coverage: dict[str, Any] = {k: payload[k] for k in
                                    ("coverage_score", "coverage_missing", "coverage_partial")
                                    if k in payload}
        yield _evt({"type": "verdict", **coverage,
                    "is_faithful": payload.get("is_faithful"),
                    "score": payload.get("faithfulness_score"),
                    "unsupported_claims": payload.get("unsupported_claims") or [],
                    "ms": timings.get("faithfulness_ms") or 0})
    yield "data: [DONE]\n\n"


def _log_cache_hit(request: Request, namespace: str) -> None:
    """Record a cache hit against the caller's key, from either query path.

    One function for both because the last copy of this block was the bug:
    it referenced `_auth` from a sibling branch's local import and raised
    UnboundLocalError on every authenticated request that took the other
    branch. Two call sites, one import.
    """
    api_key_id = getattr(request.state, "api_key_id", None)
    if api_key_id is None:
        return
    from atlas.api import auth as _auth  # noqa: PLC0415 — circular at module scope

    spawn(
        _auth.log_usage(
            api_key_id=api_key_id, namespace=namespace,
            prompt_tokens=0, completion_tokens=0, latency_ms=0, cache_hit=True,
        ),
        name="log_usage_cache_hit",
    )


async def _stream_query(
    query: str,
    pipeline: RAGPipeline,
    spend: SpendMeter | None = None,
    chat_model: str = "unknown",
    *,
    api_key_id: str | None = None,
    namespace: str = "default",
    cache: QueryCache | None = None,
    cache_key: str | None = None,
    cache_access: frozenset[str] | None = None,
    cache_version: str = "",
    probed: _Probed | None = None,
    spent_before: UsageMeter | None = None,
    trail: dict[str, Any] | None = None,
) -> AsyncIterator[str]:
    """Stream the answer, and charge the daily cap for the whole request.

    The meter lives out here so that every path through `_stream_events`
    ends up charged — including the `out_of_scope` early return, which still
    paid for a routing call and used to pay for it silently. Each stage in
    there is scoped one await at a time (`usage.counted`) rather than the
    whole body at once: an async generator runs in whichever task resumes it,
    so a scope held across a `yield` can be entered and left in two different
    contexts and quietly stop applying.

    A client that disconnects mid-stream is not charged: the cap is credited
    on normal completion because a generator being closed cannot await. That
    undercounts an abandoned request, which is the same direction the whole
    estimate used to be wrong in, but bounded by how often a client hangs up
    rather than by half of every request.

    An exception raised after the first byte cannot become a 500 — the status
    line is long gone — so it used to end the response body mid-event and
    nothing more. Every layer read that as a completed stream: the client's
    `for await` just stopped, no error was thrown, no `done` arrived, and the
    console sat on a running spinner for ever. It is now an `error` event
    followed by the `[DONE]` sentinel, so a reader that waits for either one
    terminates.

    Two things are deliberate about the recovery. The exception is logged
    with the request id before anything is emitted, because the event is what
    the user sees and the log is what gets debugged. And the cap is charged
    for what the failed request already spent, for the same reason the
    non-streaming path was fixed on 2026-09-28: a cap that only counts
    successes is one a failing deployment can walk straight through, and a
    stream that dies at generation has already paid for routing, embedding,
    retrieval and grading.

    `CancelledError` and `GeneratorExit` are re-raised untouched. Those are
    the client hanging up, not a fault: there is no socket left to write an
    event to, and swallowing them would stop the disconnect propagating.
    """
    usage = UsageMeter()
    if spent_before is not None:  # evidence reuse's search and check
        usage.merge(spent_before.by_model)
    t_total = time.perf_counter()
    # Filled in stage by stage as the events go out, and written to the cache
    # below if the run reaches the end. Created here rather than inside
    # `_stream_events` because the cache write needs the request-level clock
    # and meter that live out here, and because a generator that was torn down
    # mid-flight still has to leave its capture behind to be inspected.
    capture = _StreamCapture(query=query)
    # Which stage was in flight when it broke. Read back off the events being
    # forwarded rather than passed down as a mutable argument: every stage
    # already announces itself with a `status: "start"`, so the wrapper knows
    # without `_stream_events` having to report to it.
    stage = "routing"
    # Captured before the first yield. The middleware unbinds its contextvars
    # when `call_next` returns, and for a StreamingResponse that is before
    # this body has produced anything — so reading it lazily inside the
    # `except` would find nothing.
    request_id = _request_id()
    try:
        async for event in _stream_events(query, pipeline, usage, chat_model, capture,
                                          probed):
            if '"status": "start"' in event:
                stage = json.loads(event[len("data: "):]).get("name", stage)
            yield event
    except (asyncio.CancelledError, GeneratorExit):
        raise
    except Exception as exc:
        logger.error("query_stream_failed", stage=stage,
                     error=str(exc), error_type=type(exc).__name__)
        # The same public message the non-streaming 500 returns. When this
        # shipped it sent `str(exc)`, matching what the 500 did — one
        # convention, and the wrong one. `str(exc)` on this pipeline is
        # where the Qdrant URL, the collection name and the upstream model
        # id surface. `stage` stays: it is a fixed word from a known set,
        # and it is the field that makes the console's failure card useful.
        payload = {
            "type": "error",
            "error": _public_error(request_id),
            "stage": stage,
        }
        if is_credit_exhausted(exc):
            payload.update(error=DEMO_PAUSED, code="demo_paused")
        if request_id:
            payload["request_id"] = request_id
        yield f"data: {json.dumps(payload)}\n\n"
        yield "data: [DONE]\n\n"
        total_ms = (time.perf_counter() - t_total) * 1000
        cost = await _charge(usage, spend, api_key_id=api_key_id,
                             namespace=namespace, latency_ms=total_ms)
        logger.info(
            "query_complete",
            stream=True,
            failed=True,
            stage=stage,
            total_ms=total_ms,
            stage_ms=dict(capture.stage_ms),
            prompt_tokens=sum(u.prompt_tokens for u in usage.by_model.values()),
            completion_tokens=sum(u.completion_tokens for u in usage.by_model.values()),
            cost_usd=cost,
        )
        return
    total_ms = (time.perf_counter() - t_total) * 1000
    cost = await _charge(usage, spend, api_key_id=api_key_id,
                         namespace=namespace, latency_ms=total_ms)

    if capture.complete:
        _note_unanswered(trail, query, capture.answer, capture.classification)

    # Fire-and-forget, like the non-streaming path's write: the client has the
    # whole answer already, and nothing it does next should wait on Redis.
    # Guarded on `complete` so only a run that finished and got a verdict is
    # stored — see `_StreamCapture`.
    if cache is not None and capture.complete:
        entry = {**_cache_entry(capture, usage, total_ms), _EVIDENCE_ACL: capture.evidence_acl}
        spawn(
            cache.set(query, entry, cache_key or namespace, cache_access, cache_version),
            name="cache_set_stream",
        )
        _remember(probed, cache_key or namespace, cache_version, query, entry)

    # Same event name as the non-streaming path, with `stream` to tell them
    # apart. One name is the point: a p95 of cost / query mined from these
    # lines has to cover every query, and the last time these two paths
    # reported differently the difference went unnoticed for 90 days.
    logger.info(
        "query_complete",
        stream=True,
        failed=False,
        classification=capture.classification,
        chunks=len(capture.retrieved_chunk_ids),
        **_evidence_fields(capture.retrieved_chunk_ids),
        faithful=capture.is_faithful,
        refused=capture.complete and is_non_answer(capture.answer),
        total_ms=total_ms,
        # E5.4: which step a slow answer spent its time in, per request.
        stage_ms=dict(capture.stage_ms),
        prompt_tokens=sum(u.prompt_tokens for u in usage.by_model.values()),
        completion_tokens=sum(u.completion_tokens for u in usage.by_model.values()),
        cost_usd=cost,
    )


async def _stream_events(
    query: str,
    pipeline: RAGPipeline,
    usage: UsageMeter,
    chat_model: str = "unknown",
    capture: _StreamCapture | None = None,
    probed: _Probed | None = None,
) -> AsyncIterator[str]:
    """
    Streaming path: route → decompose? → retrieve → grade → stream tokens.

    Emits structured SSE events so the client can animate each stage in real
    time as it completes, rather than waiting for the full response.

    Event shapes:
        {"type":"stage","name":"routing","status":"start"}
        {"type":"stage","name":"routing","status":"done","classification":"simple","ms":45}
        {"type":"delta","text":"token text"}
        {"type":"done","classification":"simple","citations":[...],"is_faithful":null,"verdict_pending":true}
        {"type":"verdict","is_faithful":true,"score":1.0,"unsupported_claims":[],"ms":2140}
        {"type":"error","error":"...","stage":"grading"}

    Every stream ends with `data: [DONE]`, after a `done` event — optionally
    followed by a `verdict` — or an `error` one. The `error` event is emitted
    by `_stream_query`, not here — see its docstring for why an exception
    after the first byte cannot be a 500.

    The `done` event still carries `is_faithful: null`, because at the moment
    it is sent nothing has been checked. The verdict follows it in a separate
    `verdict` event, after the answer is already on the reader's screen —
    which is the whole reason it can run here at all. The old objection was
    that checking means buffering the full answer; by this point the answer
    is buffered either way (`full_answer` builds it for the citation map),
    and the reader is already reading. So the check costs a second LLM call
    and no perceived latency, instead of being skipped.

    `done` carries `verdict_pending` so a client knows whether to wait. A
    client reading a server that predates the `verdict` event sees no field,
    reads false, and behaves exactly as it did before; one reading a server
    with the check disabled sees false and is told the truth.
    """
    def _evt(data: dict[str, Any]) -> str:
        return f"data: {json.dumps(data)}\n\n"

    # Defaulted rather than required so this stays callable on its own, in a
    # test that only wants the event sequence. The discarded capture is the
    # honest outcome there: nothing holds it, so nothing can be cached from it.
    cap = capture if capture is not None else _StreamCapture(query=query)

    # ── Stage 1: Route ─────────────────────────────────────────────────────────
    yield _evt({"type": "stage", "name": "routing", "status": "start"})
    t0 = time.perf_counter()
    classification = await counted(usage, pipeline._router.classify(query))
    routing_ms = round((time.perf_counter() - t0) * 1000)
    cap.classification = classification
    cap.stage_ms["routing"] = routing_ms
    yield _evt({"type": "stage", "name": "routing", "status": "done",
                "classification": classification, "ms": routing_ms})

    if classification == "out_of_scope":
        # `is_faithful` is null, not true: no check ran. A refusal grounds
        # nothing and cites nothing, so there is no sense in which it passed
        # one -- and `true` here is indistinguishable, to any client, from a
        # verified answer.
        # Cached like any other answer. A refusal is the cheapest entry in the
        # cache and the most repeated question in a demo — "what is the capital
        # of France?" is what people try first — and it still costs a routing
        # call to produce. `is_faithful` stays null: the entry records that
        # nothing was checked, which is what a refusal grounds.
        cap.answer = _OUT_OF_SCOPE_ANSWER
        cap.complete = True
        yield _evt({"type": "done", "classification": "out_of_scope",
                    "answer": _OUT_OF_SCOPE_ANSWER,
                    "citations": [], "is_faithful": None,
                    "verdict_pending": False})
        yield "data: [DONE]\n\n"
        return

    # ── Stage 2: Decompose (complex only) ─────────────────────────────────────
    sub_queries = [query]
    if classification == "complex":
        yield _evt({"type": "stage", "name": "decompose", "status": "start"})
        t0 = time.perf_counter()
        sub_queries = await counted(usage, pipeline._decomposer.decompose(query))
        cap.stage_ms["decompose"] = round((time.perf_counter() - t0) * 1000)
        yield _evt({"type": "stage", "name": "decompose", "status": "done",
                    "sub_queries": len(sub_queries),
                    "ms": cap.stage_ms["decompose"]})
    cap.sub_queries = list(sub_queries)

    # ── Stage 3: Retrieve ──────────────────────────────────────────────────────
    yield _evt({"type": "stage", "name": "retrieval", "status": "start"})
    t0 = time.perf_counter()
    if probed is not None and sub_queries == [query]:
        # Evidence reuse already ran this exact search and found no match.
        retrieval = probed.retrieval
        cap.stage_ms["retrieval"] = round(probed.ms)
    else:
        retrieval = await counted(usage, pipeline._retrieve_all(sub_queries, query))
        cap.stage_ms["retrieval"] = round((time.perf_counter() - t0) * 1000)
    chunks = retrieval.chunks
    cap.retrieved_chunk_ids = [c.chunk_id for c in chunks]
    cap.evidence_acl = [list(c.metadata.acl) for c in chunks]
    # Evidence goes out as soon as retrieval finishes so the client can
    # render the trail while generation is still streaming. The citation map
    # is empty here because nothing has been generated yet; the cache entry
    # gets the same list again below, once the numbers are known.
    yield _evt({"type": "stage", "name": "retrieval", "status": "done",
                "chunks": len(chunks), "ms": cap.stage_ms["retrieval"],
                "evidence": [e.model_dump() for e in _evidence_response(retrieval.evidence, {})]})

    # ── Stage 4: Grade (fast, worth the latency for quality signal) ────────────
    yield _evt({"type": "stage", "name": "grading", "status": "start"})
    t0 = time.perf_counter()
    sufficient, score, _ = await counted(usage, pipeline._grader.grade(query, chunks))
    cap.stage_ms["grading"] = round((time.perf_counter() - t0) * 1000)
    # Unrounded in the entry, rounded in the event: the event is a label on a
    # stage strip, the entry is what a non-streaming reader gets back as
    # `grader_score`, and that path does not round either.
    cap.grader_score = score
    yield _evt({"type": "stage", "name": "grading", "status": "done",
                "score": round(score, 2), "sufficient": sufficient,
                "ms": cap.stage_ms["grading"]})

    # ── Stage 5: Generate (stream tokens) ─────────────────────────────────────
    yield _evt({"type": "stage", "name": "generation", "status": "start"})
    t0 = time.perf_counter()
    full_answer = ""
    async for delta in pipeline._generator.stream(query, chunks):
        full_answer += delta
        yield _evt({"type": "delta", "text": delta})
    # Timed server-side for the first time here. The console measures this
    # stage off its own clock, which is right for a live run and impossible
    # for a replayed one — a cached entry has to carry the number.
    cap.stage_ms["generation"] = round((time.perf_counter() - t0) * 1000)
    cap.answer = full_answer

    # Build citation map from the completed answer
    from atlas.orchestration.generator import _CITATION_RE
    cited_indices = {int(m) for m in _CITATION_RE.findall(full_answer)}
    # Annotated because the entry is also read back out of here to build the
    # citation map for the cache entry, and an inferred dict[str, object] makes
    # that comprehension untypeable.
    citations: list[dict[str, Any]] = []
    for idx in sorted(cited_indices):
        if 1 <= idx <= len(chunks):
            chunk = chunks[idx - 1]
            citations.append({
                "number": idx,
                "chunk_id": chunk.chunk_id,
                "source": chunk.metadata.source,
                "page_number": chunk.metadata.page_number,
            })
    cap.citations = citations
    # Rebuilt with the citation numbers in place, which the event sent before
    # generation could not have. A cached entry read back by a non-streaming
    # client has to carry them: that path fills `evidence[].citation`, and an
    # entry that left it null would make a cited passage look uncited.
    cap.evidence = _evidence_response(
        retrieval.evidence, {c["chunk_id"]: c["number"] for c in citations}
    )

    # The stream carries no usage block, so this one call is approximated at
    # ~4 chars/token and recorded into the same meter as the measured ones.
    # Everything else in this request — routing, the query embedding, grading
    # — was counted exactly, and before 2026-09-28 none of it was counted at
    # all.
    prompt_chars = len(query) + sum(len(c.content) for c in chunks)
    usage.record(
        chat_model,
        kind="chat",
        prompt_tokens=prompt_chars // 4,
        completion_tokens=len(full_answer) // 4,
    )
    # Null, because this path never runs the faithfulness check -- the
    # docstring above says so, and it used to send `true` anyway. The console
    # happened to render UNCHECKED (it keys off a missing score), so the UI was
    # more honest than the API, and every other client was told a never-checked
    # answer had been verified. This is the one field the project's whole claim
    # rests on, so it must not assert what was not computed.
    checking = pipeline._faithfulness.enabled
    yield _evt({"type": "done", "classification": classification,
                "citations": citations, "is_faithful": None,
                "verdict_pending": checking})

    # Cacheable from here: the answer is complete, cited and sent. The judge
    # below can revoke it, and nothing else can.
    cap.complete = True

    # ── Stage 6: Check (after `done`, so the reader waits for none of it) ─────
    if checking:
        t0 = time.perf_counter()
        try:
            verdict = await counted(
                usage, pipeline._faithfulness.check(full_answer, chunks)
            )
            payload: dict[str, Any] = {
                "type": "verdict",
                "is_faithful": verdict.is_faithful,
                "score": verdict.score,
                "unsupported_claims": verdict.unsupported_claims,
            }
        except (asyncio.CancelledError, GeneratorExit):
            raise
        except Exception as exc:
            # The answer is delivered, cited and, as far as anything knows,
            # fine. A judge that falls over must not retroactively turn a
            # finished response into a failure card — the client's error
            # branch replaces the answer with one. So this reports no
            # verdict, which is exactly what "unchecked" has always meant,
            # and the cause goes to the log where it can be triaged.
            logger.warning("stream_faithfulness_failed", error=str(exc),
                           error_type=type(exc).__name__)
            payload = {"type": "verdict", "is_faithful": None, "score": None,
                       "unsupported_claims": []}
            # Not cached. The answer is fine and the reader keeps it, but an
            # entry stored now would serve "unchecked" to everyone who asks
            # this question for the next hour, off one transient judge
            # failure. Re-running the pipeline to get a real verdict costs a
            # query; caching a missing one costs the claim the product makes.
            cap.complete = False
        payload["ms"] = round((time.perf_counter() - t0) * 1000)
        # After the timer: `ms` stays the faithfulness check's own time.
        if pipeline._coverage is not None:
            t0 = time.perf_counter()
            coverage = await counted(usage, pipeline._coverage.check(query, full_answer))
            cap.stage_ms["coverage"] = round((time.perf_counter() - t0) * 1000)
            if coverage is not None:
                cap.coverage_score = coverage.score
                cap.coverage_missing = coverage.missing
                cap.coverage_partial = coverage.partial
                payload["coverage_score"] = coverage.score
                payload["coverage_missing"] = coverage.missing
                payload["coverage_partial"] = coverage.partial
        yield _evt(payload)
        cap.is_faithful = payload["is_faithful"]
        cap.faithfulness_score = payload["score"]
        cap.unsupported_claims = list(payload["unsupported_claims"])
        cap.stage_ms["faithfulness"] = payload["ms"]

    # The out-of-scope branch above has always sent this and the success path
    # never did, so a client could not tell "finished" from "socket closed"
    # on the one path that streams an answer. Now all three endings agree.
    yield "data: [DONE]\n\n"


def _request_id() -> str:
    """This request's id, as the tracing middleware bound it.

    Read from structlog's contextvars rather than passed down from the
    handler, because every log line in the request already carries it and
    the two must agree — a public message naming an id that is not in the
    logs is worse than no id. Empty string if the middleware is not in the
    stack, which is the case in a few unit tests.
    """
    value = structlog.contextvars.get_contextvars().get("request_id", "")
    return str(value)


# Sent instead of the generic failure when the model provider refuses for lack
# of credit: a billing state, not a fault, and the visitor should be told so.
DEMO_PAUSED = (
    "Demo paused: the model provider's prepaid credit has run out, so Atlas "
    "cannot answer new questions until it is topped up. Questions answered "
    "before still load."
)


def _public_error(request_id: str) -> str:
    """What a caller is told when the pipeline raises.

    Not `str(exc)`. That is where the Qdrant URL, the collection name, the
    upstream model id and occasionally a query string end up, and it was
    being returned verbatim in a 500 body and, since this morning, in an SSE
    error event. The full exception is already logged with its type against
    this same request id, so nothing is lost by the person who can read the
    logs, and nothing is handed to the person who cannot.

    The id is in the message and not only in the `X-Request-ID` header
    because a browser console shows the body, and a bug report quotes what
    is on the screen.
    """
    if not request_id:
        return "Atlas failed to answer this query. Check the service logs."
    return (
        "Atlas failed to answer this query. Quote request id "
        f"{request_id} when reporting it; the cause is in the service logs "
        "under that id."
    )


DEMO_CAP = (
    "Today's questions without a key are used up. They start again at "
    "midnight UTC; questions answered before still load."
)
SHEET_CAP = (
    "This sheet has used today's spending limit, set by your organisation's admin. "
    "It starts again at midnight UTC (5:30 am in India); answers asked before still load."
)
ALLOWANCE_CAP = (
    "Your free allowance for today is used up. It resets at midnight UTC "
    "(5:30 am in India); answers asked before still load."
)
SELF_SERVE_CAP = (
    "Today's free allowance for everyone trying Atlas on their own files is used up. "
    "It resets at midnight UTC (5:30 am in India); answers asked before still load."
)
DAILY_CAP = (
    "Atlas has used today's spending limit (daily budget exhausted). It starts again "
    "at midnight UTC (5:30 am in India); answers asked before still load."
)
KEY_REQUIRED = "Without a key, Atlas answers questions about the demo sheet only."


def _meter_for(request: Request, app_state: AppState, namespace: str) -> SpendMeter:
    """The meter this request is charged to; a keyless one only on the demo sheet."""
    if not getattr(request.state, "demo", False):
        return app_state.spend
    if app_state.demo_spend is None or namespace != app_state.demo_namespace:
        raise HTTPException(status_code=403, detail={
            "code": "key_required", "message": KEY_REQUIRED,
            "sheet": app_state.demo_namespace,
        })
    return app_state.demo_spend


def _note_unanswered(trail: dict[str, Any] | None, question: str, answer: str,
                     classification: str) -> None:
    """E6.2: a question the sheet could not answer goes to its admins' list."""
    if classification == "out_of_scope":
        audit.emit(trail, "unanswered", question=question, reason="out_of_scope")
    elif is_non_answer(answer):
        audit.emit(trail, "unanswered", question=question, reason="not_covered")
    elif trail is not None and self_serve.is_personal(str(trail.get("org_id", ""))):
        # P1.4: the first answer from a stranger's own files ends the
        # "time to first cited answer" clock; later ones change nothing.
        spawn(funnel.answered(str(trail["org_id"])), name="funnel_answered")


async def _enforce_budget(spend: SpendMeter) -> None:
    """429 with Retry-After until UTC midnight once the daily cap is hit."""
    try:
        await spend.check()
    except BudgetExceeded as exc:
        # A coded refusal, so the console can tell a cap that lasts until
        # midnight from a per-minute limit (it used to say "wait a minute").
        detail = {"code": "daily_cap", "message": DAILY_CAP}
        if exc.scope == "demo":
            detail = {"code": "demo_cap", "message": DEMO_CAP}
        elif exc.scope == sheet_budget.POOL_SCOPE:
            detail = {"code": "self_serve_cap", "message": SELF_SERVE_CAP}
        elif sheet_budget.is_allowance(exc.scope):
            detail = {"code": "allowance_cap", "message": ALLOWANCE_CAP}
        elif exc.scope.startswith("sheet-"):
            detail = {"code": "sheet_cap", "message": SHEET_CAP}
        raise HTTPException(
            status_code=429,
            detail=detail,
            headers={"Retry-After": str(seconds_until_utc_midnight())},
        ) from exc


async def _serve_reused(request: Request, query: str, namespace: str,
                        hit: dict[str, Any], usage: UsageMeter, spend: SpendMeter | None,
                        cache: QueryCache, cache_key: str,
                        cache_access: frozenset[str] | None, version: str,
                        latency_ms: float, *, stream: bool) -> dict[str, Any]:
    """Charge the search and the fit check, keep the answer under this exact
    question too (so asking it again is a plain hit), and return it."""
    await _charge(usage, spend, api_key_id=getattr(request.state, "api_key_id", None),
                  namespace=namespace, latency_ms=latency_ms)
    served = {**hit, "query": query, "cached": True}
    # Coverage was measured against the other wording's parts, not this one's.
    served.pop("coverage_score", None)
    served.pop("coverage_missing", None)
    served.pop("coverage_partial", None)
    spawn(cache.set(query, served, cache_key, cache_access, version), name="cache_set_reuse")
    logger.info("query_evidence_reused", stream=stream, namespace=namespace,
                **_evidence_fields(hit.get("retrieved_chunk_ids") or []))
    return served


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post("/query", response_model=None)
async def query(
    body: QueryRequest,
    request: Request,
    cache: QueryCache = Depends(get_cache),
) -> QueryResponse | StreamingResponse:
    """
    Run the full RAG pipeline for a user query.

    Set `stream: true` for token-by-token Server-Sent Events response.
    Set `namespace` to query a specific corpus (default: "default").
    """
    log = logger.bind(query=body.query[:80], namespace=body.namespace)
    app_state = get_app_state(request)
    # Before the access check, so a visitor naming another sheet still hears
    # that it needs a key rather than that it does not exist.
    audit.note(request, "query", sheet=body.namespace, question=body.query)
    spend = _meter_for(request, app_state, body.namespace)
    ws = await authorize(request, body.namespace, "read")
    if self_serve.is_personal(ws.org_id):
        # P1.4: a count and a time only, never the question (funnel.py).
        # Awaited, not spawned: the answer's own count, written moments
        # later on a cache hit, must not race it and be lost.
        await funnel.asked(ws.org_id)
    spend = await sheet_budget.meter_for(ws, spend)     # E4.3: the sheet's own limit
    # Cached answers are keyed by workspace id, not name: two organisations
    # may both have a "docs", and must never be served each other's answers.
    cache_key = ws.id
    # And by the caller's access tokens (E2): an answer built from passages
    # one person may read is served only to people holding the same tokens.
    access = reader_access()
    corpus = tenancy.registry_namespace(ws)
    registry = get_registry(request)
    components = registry.get(corpus)
    pipeline = components.pipeline
    # The sheet's version (E2.3): part of the cache key, and what tells this
    # server its keyword copy is out of date after a change on another one.
    version = await sheet_version(ws)
    sparse = components.sparse_index
    if getattr(sparse, "stateless", False) is True and getattr(sparse, "listed", True) is False:
        # E5.1: the access tokens in the cache key come from the sheet's
        # listing. A server's first request read them before the listing
        # existed, so its key differed from every later one and the answer it
        # stored was never found again (seen live 2026-11-30).
        await bring_keyword_copy_up_to_date(registry, corpus, version)
    cache_access = _cache_access(access, sparse)

    # ── Streaming path ────────────────────────────────────────────────────────
    if body.stream:
        # Checked before the cap and before the reconcile, for the same reason
        # the non-streaming path checks it there: a hit calls no model, so it
        # owes the cap nothing, and it retrieves nothing, so it does not need
        # the keyword index to be current.
        cached_payload = await _reusable(cache, body.query, cache_key, cache_access, access,
                                         version)
        if cached_payload is not None:
            log.info("query_cache_hit", stream=True,
                     **_evidence_fields(cached_payload.get("retrieved_chunk_ids") or []))
            _log_cache_hit(request, body.namespace)
            _note_unanswered(audit.base(request, body.namespace), body.query,
                             str(cached_payload.get("answer", "")),
                             str(cached_payload.get("classification", "")))
            return StreamingResponse(
                _replay_stream(cached_payload),
                media_type="text/event-stream",
                # `deferred` / `disabled` by what this response will actually
                # send, which is what the header means to a client waiting on
                # a verdict event — not by whether the checker is enabled now.
                # An entry stored before the check existed carries no verdict,
                # and promising one would leave a reader waiting for an event
                # that is never coming.
                headers={"X-Faithfulness": (
                             "deferred"
                             if cached_payload.get("faithfulness_score") is not None
                             or cached_payload.get("is_faithful") is not None
                             else "disabled"
                         ),
                         "X-Namespace": body.namespace,
                         "X-Cache": "hit"},
            )
        await _enforce_budget(spend)
        # Half of retrieval is this process's own keyword index, and it is a
        # cache of Qdrant rather than a second copy of record. Reconcile
        # before the pipeline reads it, or a document indexed by the other
        # instance is missing from the keyword half of every search this one
        # serves. Within the TTL this is free; see `reconcile_sparse`.
        await bring_keyword_copy_up_to_date(registry, corpus, version)
        spent = UsageMeter()
        t_reuse = time.perf_counter()
        try:
            hit, probed = await _try_reuse(app_state.reuse, pipeline, body.query, cache_key,
                                           version, access, spent)
        except Exception:
            await _charge(spent, spend, api_key_id=getattr(request.state, "api_key_id", None),
                          namespace=body.namespace,
                          latency_ms=(time.perf_counter() - t_reuse) * 1000)
            raise
        if hit is not None:
            served = await _serve_reused(request, body.query, body.namespace, hit, spent,
                                         spend, cache, cache_key, cache_access, version,
                                         (time.perf_counter() - t_reuse) * 1000, stream=True)
            return StreamingResponse(
                _replay_stream(served), media_type="text/event-stream",
                headers={"X-Faithfulness": "deferred", "X-Namespace": body.namespace,
                         "X-Cache": "reuse"},
            )
        log.info("query_stream_start")
        return StreamingResponse(
            _stream_query(
                body.query, pipeline, spend, app_state.chat_model,
                api_key_id=getattr(request.state, "api_key_id", None),
                namespace=body.namespace,
                cache=cache, cache_key=cache_key, cache_access=cache_access,
                cache_version=version, probed=probed, spent_before=spent,
                trail=audit.base(request, body.namespace),
            ),
            media_type="text/event-stream",
            # Was "skipped-streaming", which stopped being true on
            # 2026-10-25: the check now runs after the answer is streamed and
            # its result arrives as a `verdict` event. "deferred" says where
            # to look for it; "disabled" is the only case with no verdict
            # coming, and a header that claimed otherwise would send a client
            # looking for an event that is never sent.
            headers={"X-Faithfulness": (
                         "deferred" if pipeline._faithfulness.enabled else "disabled"
                     ),
                     "X-Namespace": body.namespace,
                     "X-Cache": "miss"},
        )

    # ── Standard path ─────────────────────────────────────────────────────────
    # The namespace is a separate argument, not a prefix glued onto the query.
    # Glued on it was inside the hash, so no amount of string work could find
    # one corpus's entries again -- which is why an ingest could not invalidate
    # them and a corpus answered from before its newest document for an hour.
    cached_payload = await _reusable(cache, body.query, cache_key, cache_access, access, version)
    if cached_payload is not None:
        log.info("query_cache_hit",
                 **_evidence_fields(cached_payload.get("retrieved_chunk_ids") or []))
        response = QueryResponse.model_validate(cached_payload)
        response.cached = True
        _log_cache_hit(request, body.namespace)
        _note_unanswered(audit.base(request, body.namespace), body.query, response.answer,
                         response.classification)
        return response

    # Cache hits are free, so the cap is checked only once we know we will
    # call the model. Same for the reconcile: a cached answer does not
    # retrieve, so it does not need the keyword index to be current.
    await _enforce_budget(spend)
    await bring_keyword_copy_up_to_date(registry, corpus, version)
    log.info("query_start")
    t_total = time.perf_counter()

    # One meter for this request. Providers are shared across requests, so
    # this is a scope rather than a delta on their lifetime counters.
    with usage_scope() as usage:
        try:
            hit, probed = await _try_reuse(app_state.reuse, pipeline, body.query, cache_key,
                                           version, access, usage)
            if hit is None:
                result = await (pipeline.run(body.query) if probed is None
                                else pipeline.run(body.query, probe=probed.retrieval))
        except Exception as exc:
            log.error("query_pipeline_failed", error=str(exc),
                      error_type=type(exc).__name__)
            # Charged anyway: a pipeline that failed at the faithfulness check
            # has already paid for everything before it, and a cap that only
            # counts successes is a cap a failing deployment can walk through.
            # Through `_charge` for the same reason the streaming path is:
            # this used to reach the cap alone, so a failing deployment's
            # spend was real but absent from `/metrics` and from the per-key
            # counters `cost / query` is derived from.
            await _charge(
                usage, spend,
                api_key_id=getattr(request.state, "api_key_id", None),
                namespace=body.namespace,
                latency_ms=(time.perf_counter() - t_total) * 1000,
            )
            if is_credit_exhausted(exc):
                raise HTTPException(
                    status_code=503,
                    detail={"code": "demo_paused", "message": DEMO_PAUSED},
                ) from exc
            raise HTTPException(
                status_code=500, detail=_public_error(_request_id())
            ) from exc

    total_ms = (time.perf_counter() - t_total) * 1000
    if hit is not None:
        served = await _serve_reused(request, body.query, body.namespace, hit, usage, spend,
                                     cache, cache_key, cache_access, version, total_ms,
                                     stream=False)
        return QueryResponse.model_validate(served)
    _note_unanswered(audit.base(request, body.namespace), body.query, result.answer,
                     result.classification)
    if probed is not None and result.sub_queries == [body.query]:
        # The probe was this run's first search; its time belongs there.
        result.stage_ms["retrieval"] = result.stage_ms.get("retrieval", 0.0) + probed.ms
    timings = _stage_timings(result.stage_ms, total_ms)

    response = _build_response(result, timings, usage)

    # Cap, Prometheus counters and the per-key usage log, all through the one
    # function the streaming path also calls. The `type` label is split
    # prompt/completion in there: it was once passed "total", which no
    # dashboard could separate from a sum over the other two.
    api_key_id = getattr(request.state, "api_key_id", None)
    await _charge(usage, spend, api_key_id=api_key_id,
                  namespace=body.namespace, latency_ms=timings.total_ms)

    # Fire-and-forget: cache (never block the response). The per-key usage
    # record used to be written here too, a second time — `_charge` above
    # already writes it. The duplicate survived the 2026-10-23
    # consolidation and did two things: it doubled every authenticated
    # query in the counters BUDGET.md reads, and it referenced `_auth`,
    # which is only imported inside the cache-hit branch above, so an
    # authenticated cache miss raised UnboundLocalError — that is every
    # real production query on this path. Neither showed up in the suite
    # because the route fixture disables auth, so `api_key_id` is None and
    # the whole block was dead in tests. Pinned now by a test that sets the
    # key id on the request scope.
    entry = {**response.model_dump(), _EVIDENCE_ACL: [
        list(c.metadata.acl) for c in result.retrieved_chunks]}
    spawn(cache.set(body.query, entry, cache_key, cache_access, version), name="cache_set")
    _remember(probed, cache_key, version, body.query, entry)

    # Tokens and cost are logged here, not only returned in the body and
    # summed into counters, because a sum cannot be turned back into a
    # distribution. On 2026-10-22 `cost / query` had to be answered from the
    # Firestore counters, which store totals: that gives a mean over n=34 and
    # no p95 at all, while the ceiling it is judged against is a per-query
    # one. One line per query in Cloud Logging is what makes the percentile
    # recoverable later without paying for the queries again.
    log.info(
        "query_complete",
        stream=False,
        classification=result.classification,
        chunks=len(result.retrieved_chunks),
        **_evidence_fields([c.chunk_id for c in result.retrieved_chunks]),
        faithful=result.is_faithful,
        refused=is_non_answer(result.answer),
        total_ms=timings.total_ms,
        stage_ms=dict(result.stage_ms),
        prompt_tokens=response.token_usage.prompt_tokens,
        completion_tokens=response.token_usage.completion_tokens,
        cost_usd=response.token_usage.estimated_cost_usd,
    )
    return response
