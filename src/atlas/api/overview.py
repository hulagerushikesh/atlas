"""
The admin overview (E4.4): one screen per organisation for sources, members,
usage and spend.

Everything here was already recorded somewhere: questions and their outcomes
in the audit record (E4.1), spend per sheet per day in the spend store
(E4.3), passages in the index, Drive state in the connection record. What was
missing was one place that puts them side by side for a period, so an admin
can see which sheet is used, by how many people, what it costs, and whether
its documents are in step, without opening four dialogs.

`summarise` is pure and does the counting; `build` reads the stores. Reading
is bounded: one page of the audit record (the newest `SCAN` entries) and
`days` small reads of the spend store per sheet. A busier organisation than
that gets `truncated: true` rather than a slow page.
"""

from __future__ import annotations

import asyncio
import datetime as dt
from collections.abc import Iterable
from typing import Any

import structlog

from atlas.api import funnel, self_serve, sheet_budget, tenancy
from atlas.api.budget import SpendMeter
from atlas.connectors import connections
from atlas.cost import USD_TO_INR

logger = structlog.get_logger(__name__)

SCAN = 5000
QUESTION_ACTIONS = frozenset({"query", "mcp.search"})


def day_list(today: dt.date, days: int) -> list[str]:
    """ISO dates, oldest first, ending today (UTC, as the spend store counts)."""
    return [(today - dt.timedelta(days=n)).isoformat() for n in range(days - 1, -1, -1)]


def _day(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.UTC).date().isoformat()


def summarise(entries: Iterable[dict[str, Any]], days: list[str]) -> dict[str, Any]:
    """Questions, outcomes and askers per sheet per day, from audit entries."""
    index = {d: i for i, d in enumerate(days)}
    sheets: dict[str, dict[str, Any]] = {}
    askers: set[str] = set()
    by_day = [0] * len(days)

    def row(name: str) -> dict[str, Any]:
        return sheets.setdefault(name, {
            "questions": 0, "questions_by_day": [0] * len(days), "refused": 0,
            "unanswered": 0, "marked_down": 0, "askers": set()})

    for e in entries:
        i = index.get(_day(float(e.get("ts", 0))))
        sheet = e.get("sheet")
        if i is None or not sheet:
            continue
        action = e.get("action")
        if action in QUESTION_ACTIONS:
            r = row(sheet)
            if int(e.get("status", 200)) >= 400:
                # Refused at the door (no access, limit reached): not an answer.
                r["refused"] += 1
                continue
            who = str((e.get("actor") or {}).get("id", ""))
            r["questions"] += 1
            r["questions_by_day"][i] += 1
            r["askers"].add(who)
            askers.add(who)
            by_day[i] += 1
        elif action == "unanswered":
            row(sheet)["unanswered"] += 1
        elif action == "feedback" and (e.get("detail") or {}).get("rating") == "down":
            row(sheet)["marked_down"] += 1

    return {
        "questions_by_day": by_day,
        "active_people": len(askers - {""}),
        "sheets": {name: {**r, "askers": len(r["askers"] - {""})} for name, r in sheets.items()},
    }


async def _spend_by_day(backend: Any, prefix: str, days: list[str]) -> list[float]:
    totals = await asyncio.gather(*(backend.total(f"{prefix}{d}") for d in days))
    return [round(float(t) * USD_TO_INR, 2) for t in totals]


async def _sources(registry: Any, ws: tenancy.Workspace) -> dict[str, Any]:
    """Documents and passages; None for what the index could not tell us."""
    namespace = tenancy.registry_namespace(ws)
    try:
        passages = await registry.dense_chunk_count(namespace)
    except Exception:  # noqa: BLE001 -- the overview still answers
        passages = None
    documents = None
    try:
        sparse = registry.get(namespace).sparse_index
        documents = len(sparse.sources()) if sparse else None
    except Exception:  # noqa: BLE001
        pass
    return {"documents": documents, "passages": passages}


async def _drive(ws: tenancy.Workspace) -> dict[str, Any] | None:
    try:
        view = connections.public_view(await connections.get(ws.id))
    except Exception:  # noqa: BLE001
        return None
    if not view.get("connected"):
        return None
    return {k: view.get(k) for k in ("files", "last_sync", "syncing", "error")}


async def build(org_id: str, registry: Any, spend: SpendMeter, days: int,
                today: dt.date | None = None) -> dict[str, Any]:
    store = tenancy.get_tenancy()
    span = day_list(today or dt.datetime.now(dt.UTC).date(), days)
    workspaces = sorted(await store.list_workspaces(org_id), key=lambda w: w.name)
    entries = await store.list_audit(org_id, limit=SCAN)
    usage = summarise(entries, span)
    users = await store.list_users(org_id)
    admins = 0
    for user in users:
        subject = await store.get_subject("user", user.id)
        admins += bool(subject and subject.org_admin)

    async def sheet_row(ws: tenancy.Workspace) -> dict[str, Any]:
        used = usage["sheets"].get(ws.name) or {
            "questions": 0, "questions_by_day": [0] * len(span), "refused": 0,
            "unanswered": 0, "marked_down": 0, "askers": 0}
        sources, drive, limits, by_day = await asyncio.gather(
            _sources(registry, ws), _drive(ws), sheet_budget.view(ws, spend),
            _spend_by_day(spend.backend, f"{sheet_budget.scope(ws)}-", span))
        return {"sheet": ws.name, **sources, "drive": drive, **used,
                "spend_by_day_inr": by_day, "daily_inr": limits["daily_inr"],
                "spent_today_inr": limits["spent_today_inr"], "stopped": limits["stopped"]}

    sheets = await asyncio.gather(*(sheet_row(ws) for ws in workspaces))
    oldest = min((float(e["ts"]) for e in entries), default=None)
    owner = self_serve.config().owner_org
    return {
        # P1.4: strangers on their own files, for the owner's organisation only.
        "self_serve": await funnel.numbers(span) if owner and org_id == owner else None,
        "days": span,
        "questions_by_day": usage["questions_by_day"],
        "people": {"members": len(users), "admins": admins,
                   "invited": len(await store.list_invitations(org_id)),
                   "active": usage["active_people"]},
        # The audit page did not reach back to the first day: counts are low.
        "truncated": len(entries) >= SCAN and oldest is not None and _day(oldest) > span[0],
        "overall": {"daily_inr": round(spend.budget_usd * USD_TO_INR, 2),
                    "spend_by_day_inr": await _spend_by_day(spend.backend, "", span)},
        "sheets": list(sheets),
    }
