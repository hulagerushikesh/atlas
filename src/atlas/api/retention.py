"""
P1: a personal sheet's files are deleted 30 days after its last question
(docs/p1-own-documents.md §6; promised on the privacy page and the consent box).

"Last question" falls back to the last upload, then to the sheet's creation,
so files uploaded and never asked about are deleted 30 days after the upload.
The sheet and the account stay, empty, so the person can start again (their
place in the self-serve total is free until they upload); their
event counts (funnel.py) stay too, since they hold no file or question text.

When: from `/warm`, which `atlas-keepwarm` calls every ten minutes, on an
instance that is already warm (never inside a start-up probe). The first call
of a UTC day does the work and the rest of the day's calls return at once.
That replaces the design's "nightly backup job", which runs in a separate
container without the service's index, cache or settings: the same schedule
idea, with no new scheduler and no new cost. A day with more due sheets than
one call takes carries on at the next call, ten minutes later.
"""

from __future__ import annotations

import datetime as dt
import time
from typing import Any

import structlog

from atlas.api import funnel, self_serve, tenancy
from atlas.api.cache import QueryCache
from atlas.api.sheets import bring_keyword_copy_up_to_date, sheet_changed, sheet_version
from atlas.interfaces.document import document_id

logger = structlog.get_logger(__name__)

STATE_KIND = "self_serve_upkeep"
STATE_KEY = "retention"
PER_CALL = 5

_done_day = ""   # this process already finished today's sweep


def _day(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.UTC).date().isoformat()


def last_activity(sheet: dict[str, Any], activity: dict[str, Any]) -> float:
    """The newest of last question, last upload and creation."""
    return max(float(activity.get("last_question_at") or 0),
               float(sheet.get("last_upload_at") or 0),
               float(sheet.get("created_at") or 0))


def is_due(sheet: dict[str, Any], activity: dict[str, Any], now: float, idle_days: int) -> bool:
    """Files to delete, and none of them asked about or added for *idle_days*."""
    holds = bool(sheet.get("files")) or (
        float(sheet.get("last_upload_at") or 0) > float(sheet.get("cleared_at") or 0))
    return holds and now - last_activity(sheet, activity) >= idle_days * 86400


async def clear_sheet(registry: Any, cache: QueryCache, ws: tenancy.Workspace,
                      record: dict[str, Any]) -> tuple[int, int]:
    """Delete every file on *ws* from both searches, with its cached answers,
    and empty its record. Returns (files, passages)."""
    corpus = tenancy.registry_namespace(ws)
    await bring_keyword_copy_up_to_date(registry, corpus, await sheet_version(ws))
    components = registry.get(corpus)
    listed = {str(r["source"]) for r in components.sparse_index.sources()} \
        if components.sparse_index else set()
    sources = sorted(listed | set(record.get("files") or {}))
    removed = 0
    for source in sources:
        removed += await components.indexer.delete_document(document_id(source))
    await sheet_changed(registry, corpus, ws, cache)
    record["files"] = {}
    record["released"] = True   # its place goes to whoever needs one
    record.pop("suggestions", None)
    await self_serve.save(ws, record)
    return len(sources), removed


async def due_sheets(now: float, idle_days: int) -> list[tuple[tenancy.Workspace, dict[str, Any]]]:
    store = tenancy.get_tenancy()
    activity = {str(a.get("org_id")): a for a in await store.list_records(funnel.KIND)}
    found = []
    for sheet in await store.list_records(self_serve.KIND):
        ws = await store.get_workspace(str(sheet.get("workspace_id", "")))
        if ws is None or not self_serve.is_personal(ws.org_id):
            continue
        if is_due(sheet, activity.get(ws.org_id, {}), now, idle_days):
            found.append((ws, sheet))
    return found


async def sweep(registry: Any, cache: QueryCache, now: float | None = None,
                limit: int = PER_CALL) -> dict[str, Any] | None:
    """Empty the sheets that are due. None when today's sweep is already done."""
    global _done_day
    now = now or time.time()
    today = _day(now)
    if _done_day == today:
        return None
    store = tenancy.get_tenancy()
    state = await store.get_record(STATE_KIND, STATE_KEY) or {}
    if state.get("done_day") == today:
        _done_day = today
        return None
    due = await due_sheets(now, self_serve.config().idle_days)
    cleared = failed = 0
    for ws, record in due[:limit]:
        try:
            files, passages = await clear_sheet(registry, cache, ws, record | {"cleared_at": now})
        except Exception as exc:  # noqa: BLE001 -- the next call tries it again
            failed += 1
            logger.error("self_serve_expiry_failed", workspace_id=ws.id, error=str(exc))
            continue
        cleared += 1
        logger.info("self_serve_sheet_expired", workspace_id=ws.id, files=files,
                    passages=passages)
    left = len(due) - cleared
    if left == 0:
        await store.put_record(STATE_KIND, STATE_KEY, tenancy.PUBLIC_ORG_ID,
                               {"done_day": today, "cleared": cleared})
        _done_day = today
    logger.info("self_serve_retention", due=len(due), cleared=cleared, failed=failed, left=left)
    return {"due": len(due), "cleared": cleared, "failed": failed, "left": left}


def reset() -> None:
    """Forget that today's sweep ran (tests)."""
    global _done_day
    _done_day = ""
