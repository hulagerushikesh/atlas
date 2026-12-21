"""
P1.4: the numbers that say whether strangers want Atlas (docs/p1-own-documents.md §7).

One small record per personal organisation, holding events only, never a
question or a file's text:

    signed_up_at       first Google sign-in
    first_upload_at    first upload that indexed a file, with its files and pages
    refused            files refused, counted by reason, across every upload
    first_answer_at    first question answered from their files (not "not covered")
    last_question_at   what the 30-day clean-up measures from (retention.py)
    questions_by_day   questions per UTC day, the last 31 days
    active_days        days with a question; two or more means they came back

Kept per organisation, not per sheet, so the clean-up emptying a sheet does
not erase the history. Every write is best-effort: a failed count is logged
and the request it describes stands.
"""

from __future__ import annotations

import datetime as dt
import statistics
import time
from collections.abc import Iterable
from typing import Any

import structlog

from atlas.api import tenancy

logger = structlog.get_logger(__name__)

KIND = "self_serve_activity"
KEEP_DAYS = 31
FIVE_MINUTES = 300.0


def _day(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.UTC).date().isoformat()


def reason_key(reason: str) -> str:
    """A refusal's message as a short, countable reason."""
    text = reason.lower()
    if "no loader" in text:
        return "file_type"
    if "empty" in text:
        return "empty"
    if "page" in text:
        return "page_limit"
    if " mb " in text or "byte" in text:
        return "too_big"
    if "files" in text or "file limit" in text:
        return "file_limit"
    return "other"


# ── pure updates (tested) ─────────────────────────────────────────────────────


def on_sign_up(record: dict[str, Any], now: float) -> dict[str, Any]:
    record.setdefault("signed_up_at", now)
    return record


def on_upload(record: dict[str, Any], files: int, pages: int, refused: Iterable[str],
              now: float) -> dict[str, Any]:
    counts = record.setdefault("refused", {})
    for reason in refused:
        key = reason_key(reason)
        counts[key] = counts.get(key, 0) + 1
    if files and "first_upload_at" not in record:
        record["first_upload_at"] = now
        record["first_upload"] = {"files": files, "pages": pages}
    return record


def on_question(record: dict[str, Any], now: float) -> dict[str, Any]:
    today = _day(now)
    if record.get("last_question_day") != today:
        record["active_days"] = int(record.get("active_days") or 0) + 1
        record["last_question_day"] = today
    record["last_question_at"] = now
    days = record.setdefault("questions_by_day", {})
    days[today] = days.get(today, 0) + 1
    oldest = _day(now - KEEP_DAYS * 86400)
    record["questions_by_day"] = {d: n for d, n in days.items() if d > oldest}
    return record


def on_answer(record: dict[str, Any], now: float) -> dict[str, Any]:
    record.setdefault("first_answer_at", now)
    return record


def summarise(records: Iterable[dict[str, Any]], days: list[str]) -> dict[str, Any]:
    """The overview's tiles: how many got how far, and how fast."""
    rows = list(records)
    waits = sorted(float(r["first_answer_at"]) - float(r["signed_up_at"])
                   for r in rows if "first_answer_at" in r and "signed_up_at" in r)
    refused: dict[str, int] = {}
    by_day = [0] * len(days)
    index = {d: i for i, d in enumerate(days)}
    for r in rows:
        for key, n in (r.get("refused") or {}).items():
            refused[key] = refused.get(key, 0) + int(n)
        for d, n in (r.get("questions_by_day") or {}).items():
            if d in index:
                by_day[index[d]] += int(n)
    return {
        "signed_up": sum("signed_up_at" in r for r in rows),
        "uploaded": sum("first_upload_at" in r for r in rows),
        "answered": len(waits),
        "came_back": sum(int(r.get("active_days") or 0) >= 2 for r in rows),
        "median_minutes_to_answer": round(statistics.median(waits) / 60, 1) if waits else None,
        "answered_within_5_min": sum(w <= FIVE_MINUTES for w in waits),
        "questions_by_day": by_day,
        "refused": refused,
    }


# ── the store ─────────────────────────────────────────────────────────────────


async def _update(org_id: str, change: Any, *args: Any) -> None:
    """Read, change, write one organisation's record. Never raises."""
    store = tenancy.get_tenancy()
    try:
        record = await store.get_record(KIND, org_id) or {"org_id": org_id}
        await store.put_record(KIND, org_id, org_id, change(record, *args))
    except Exception as exc:  # noqa: BLE001 -- a lost count must not fail the request
        logger.warning("self_serve_funnel_write_failed", org_id=org_id,
                       event=change.__name__, error=str(exc))


async def signed_up(org_id: str, now: float | None = None) -> None:
    await _update(org_id, on_sign_up, now or time.time())


async def uploaded(org_id: str, files: int, pages: int, refused: list[str],
                   now: float | None = None) -> None:
    await _update(org_id, on_upload, files, pages, refused, now or time.time())


async def asked(org_id: str, now: float | None = None) -> None:
    await _update(org_id, on_question, now or time.time())


async def answered(org_id: str, now: float | None = None) -> None:
    await _update(org_id, on_answer, now or time.time())


async def activity(org_id: str) -> dict[str, Any]:
    return await tenancy.get_tenancy().get_record(KIND, org_id) or {}


async def numbers(days: list[str]) -> dict[str, Any]:
    return summarise(await tenancy.get_tenancy().list_records(KIND), days)
