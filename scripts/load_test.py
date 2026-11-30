#!/usr/bin/env python3
"""E5.3 load test: questions at a fixed rate against a live Atlas.

Open loop: requests start on schedule whether or not earlier ones have
finished, so a slow server shows up as latency and errors instead of the
test quietly slowing down to match it.

Phases (each prints one summary line; --out writes all of them as JSON):
    warm      ask each question once, a few at a time, so the cache holds it
    cached    --rate questions a second for --seconds, drawn from the warm set
    fresh     never-asked wordings at --fresh-rates, --fresh-seconds each:
              what the server can answer when the cache cannot help

Every fresh question is a paid answer (≈₹0.2). The live daily spend cap
still applies; a 429 from it ends the phase early and is reported.

Usage:
    ATLAS_LOAD_KEY=... python scripts/load_test.py --rate 50 --seconds 60 \
        --fresh-rates 0.5,1,2 --fresh-seconds 30 --out report.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import random
import statistics
import sys
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import httpx

BASE = "https://atlas.hulage.in"
QUESTIONS = Path(__file__).resolve().parent.parent / "eval_data" / "duckdb_release.json"
# Wordings that change the cache key and not the question. Evidence reuse is
# off live, so each is a fresh, paid answer.
FRESH_PREFIXES = ("Briefly: ", "In short, ", "Quick question: ", "Please explain: ",
                  "Help me understand: ", "One line: ")


@dataclass
class Result:
    status: int
    ms: float
    cached: bool = False
    error: str = ""


@dataclass
class Summary:
    phase: str
    planned_rate: float
    sent: int
    ok: int
    cached: int
    errors: dict[str, int] = field(default_factory=dict)
    achieved_rate: float = 0.0
    p50_ms: float = 0.0
    p95_ms: float = 0.0
    p99_ms: float = 0.0
    max_ms: float = 0.0
    stopped_early: str = ""


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile; 0 for no values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, min(len(ordered), math.ceil(pct / 100 * len(ordered))))
    return ordered[rank - 1]


def summarise(phase: str, rate: float, results: list[Result], wall_s: float,
              stopped_early: str = "") -> Summary:
    ok = [r for r in results if r.status == 200]
    errors: dict[str, int] = {}
    for r in results:
        if r.status != 200:
            key = r.error or str(r.status)
            errors[key] = errors.get(key, 0) + 1
    times = [r.ms for r in ok]
    return Summary(
        phase=phase, planned_rate=rate, sent=len(results), ok=len(ok),
        cached=sum(r.cached for r in ok), errors=errors,
        achieved_rate=round(len(ok) / wall_s, 2) if wall_s > 0 else 0.0,
        p50_ms=round(statistics.median(times), 1) if times else 0.0,
        p95_ms=round(percentile(times, 95), 1), p99_ms=round(percentile(times, 99), 1),
        max_ms=round(max(times), 1) if times else 0.0, stopped_early=stopped_early,
    )


def fresh_questions(base: list[str], n: int, seed: int) -> list[str]:
    """*n* distinct wordings never asked before (prefix × question, shuffled)."""
    pool = [p + q[0].lower() + q[1:] for p in FRESH_PREFIXES for q in base]
    random.Random(seed).shuffle(pool)
    if n > len(pool):
        raise ValueError(f"only {len(pool)} fresh wordings, {n} wanted")
    return pool[:n]


async def ask(client: httpx.AsyncClient, question: str, namespace: str) -> Result:
    start = time.perf_counter()
    try:
        r = await client.post("/query", json={"query": question, "namespace": namespace,
                                              "stream": False})
    except httpx.HTTPError as exc:
        return Result(0, (time.perf_counter() - start) * 1000, error=type(exc).__name__)
    ms = (time.perf_counter() - start) * 1000
    if r.status_code != 200:
        detail = ""
        try:
            body = r.json()
            raw = body.get("detail", body.get("error", ""))
            detail = raw.get("code", "") if isinstance(raw, dict) else str(raw)[:40]
        except ValueError:
            pass
        return Result(r.status_code, ms, error=f"{r.status_code} {detail}".strip())
    return Result(200, ms, cached=bool(r.json().get("cached")))


def _budget_stop(results: list[Result]) -> str:
    """A spend cap's refusal (daily_cap, sheet_cap, demo_cap), or ""."""
    for r in results:
        if r.status == 429 and r.error.endswith("_cap"):
            return r.error
    return ""


async def open_loop(client: httpx.AsyncClient, questions: list[str], rate: float,
                    seconds: float, namespace: str, phase: str) -> Summary:
    """Start one question every 1/rate seconds for *seconds*; wait for all."""
    n = max(1, int(rate * seconds))
    tasks: list[asyncio.Task[Result]] = []
    start = time.perf_counter()
    stop = ""
    for i in range(n):
        delay = start + i / rate - time.perf_counter()
        if delay > 0:
            await asyncio.sleep(delay)
        done = [t.result() for t in tasks if t.done()]
        if stop := _budget_stop(done):
            break
        tasks.append(asyncio.create_task(ask(client, questions[i % len(questions)], namespace)))
    results = list(await asyncio.gather(*tasks))
    wall = time.perf_counter() - start
    return summarise(phase, rate, results, wall, stop or _budget_stop(results))


async def warm(client: httpx.AsyncClient, questions: list[str], namespace: str) -> Summary:
    sem = asyncio.Semaphore(4)

    async def one(q: str) -> Result:
        async with sem:
            return await ask(client, q, namespace)

    start = time.perf_counter()
    results = list(await asyncio.gather(*(one(q) for q in questions)))
    return summarise("warm", 0.0, results, time.perf_counter() - start)


def _line(s: Summary) -> str:
    err = ", ".join(f"{k}×{v}" for k, v in s.errors.items()) or "none"
    tail = f"  STOPPED: {s.stopped_early}" if s.stopped_early else ""
    return (f"{s.phase:<12} planned {s.planned_rate:>5}/s  sent {s.sent:>5}  ok {s.ok:>5}  "
            f"cached {s.cached:>5}  achieved {s.achieved_rate:>6}/s  p50 {s.p50_ms:>7} ms  "
            f"p95 {s.p95_ms:>7} ms  p99 {s.p99_ms:>7} ms  errors {err}{tail}")


async def main(args: argparse.Namespace) -> int:
    key = os.environ.get("ATLAS_LOAD_KEY", "")
    if not key:
        print("ATLAS_LOAD_KEY is not set", file=sys.stderr)
        return 2
    samples = json.loads(QUESTIONS.read_text())["samples"]
    base = [s["question"] for s in samples][: args.questions]
    limits = httpx.Limits(max_connections=400, max_keepalive_connections=100)
    report: list[Summary] = []
    async with httpx.AsyncClient(base_url=args.base, timeout=args.timeout, limits=limits,
                                 headers={"Authorization": f"Bearer {key}"}) as client:
        if not args.skip_warm:
            report.append(await warm(client, base, args.namespace))
            print(_line(report[-1]), flush=True)
        if args.seconds > 0:
            pool = list(base)
            random.Random(args.seed).shuffle(pool)
            report.append(await open_loop(client, pool, args.rate, args.seconds,
                                          args.namespace, "cached"))
            print(_line(report[-1]), flush=True)
        rates = [float(r) for r in args.fresh_rates.split(",") if r.strip()]
        total = sum(max(1, int(r * args.fresh_seconds)) for r in rates)
        fresh = fresh_questions(base, total, args.seed) if rates else []
        used = 0
        for rate in rates:
            n = max(1, int(rate * args.fresh_seconds))
            s = await open_loop(client, fresh[used:used + n], rate, args.fresh_seconds,
                                args.namespace, f"fresh@{rate:g}")
            used += n
            report.append(s)
            print(_line(s), flush=True)
            if s.stopped_early:
                break
    if args.out:
        Path(args.out).write_text(json.dumps([asdict(s) for s in report], indent=2))
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--base", default=BASE)
    p.add_argument("--namespace", default="duckdb")
    p.add_argument("--questions", type=int, default=20, help="warm-set size")
    p.add_argument("--rate", type=float, default=50.0)
    p.add_argument("--seconds", type=float, default=60.0)
    p.add_argument("--fresh-rates", default="", help="e.g. 0.5,1,2 (paid answers)")
    p.add_argument("--fresh-seconds", type=float, default=30.0)
    p.add_argument("--timeout", type=float, default=130.0)
    p.add_argument("--seed", type=int, default=53)
    p.add_argument("--skip-warm", action="store_true")
    p.add_argument("--out", default="")
    sys.exit(asyncio.run(main(p.parse_args())))
