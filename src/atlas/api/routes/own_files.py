"""
A self-serve person's own sheet (P1, docs/p1-own-documents.md §5).

    GET    /me/sheet              their sheet, its files and pages, limits, today's allowance
    POST   /me/sheet/suggestions  three questions written from their own passages (B3)
    DELETE /me/sheet/documents    delete every file on it, passages and cached answers too

Signed-in people in a personal organisation only. Everyone else is told
there is no personal sheet here, which is true: an organisation's sheets
are managed from Members.
"""

from __future__ import annotations

from typing import Any

import structlog
from fastapi import APIRouter, HTTPException, Request

from atlas.api import audit, self_serve, sheet_budget, suggestions, tenancy
from atlas.api.authz import access_unavailable
from atlas.api.dependencies import get_app_state, get_principal, get_registry
from atlas.api.routes.query import _enforce_budget
from atlas.api.sheets import bring_keyword_copy_up_to_date, sheet_changed, sheet_version
from atlas.cost import estimate_usage_cost
from atlas.interfaces.document import document_id
from atlas.usage import usage_scope

logger = structlog.get_logger(__name__)
router = APIRouter()


def _person(request: Request) -> tenancy.Principal:
    principal = get_principal(request)
    if (principal.kind != "user" or getattr(request.state, "api_key_id", None) is not None
            or not self_serve.is_personal(principal.org_id or "")):
        raise HTTPException(status_code=404, detail={
            "code": "no_personal_sheet",
            "message": "This account has no personal sheet; its sheets are its organisation's."})
    return principal


async def _sheet(principal: tenancy.Principal) -> tenancy.Workspace | None:
    try:
        found = await tenancy.get_tenancy().list_workspaces(principal.org_id or "")
    except Exception as exc:
        raise access_unavailable() from exc
    return found[0] if found else None


@router.get("/me/sheet")
async def my_sheet(request: Request) -> dict[str, Any]:
    principal = _person(request)
    cfg = self_serve.config()
    limits = {"max_files": cfg.max_files, "max_pages": cfg.max_pages,
              "max_file_mb": cfg.max_file_bytes // (1024 * 1024),
              "upload_interval_s": cfg.upload_interval_s}
    ws = await _sheet(principal)
    if ws is None:
        # Signed in while every self-serve sheet was taken.
        return {"sheet": None, "full": True, "files": [], "pages_used": 0, "limits": limits,
                "allowance": None, "suggestions": []}
    record = await self_serve.record_for(ws)
    files = record.get("files") or {}
    spend = await sheet_budget.view(ws, get_app_state(request).spend)
    return {
        "sheet": ws.name, "full": False,
        "files": [{"name": n, "pages": p} for n, p in sorted(files.items())],
        "pages_used": sum(files.values()), "limits": limits,
        "allowance": {"daily_inr": spend["daily_inr"], "spent_today_inr": spend["spent_today_inr"],
                      "stopped": spend["stopped"]},
        "suggestions": suggestions.stored(record),
    }


@router.post("/me/sheet/suggestions")
async def suggest(request: Request) -> dict[str, Any]:
    """Three questions from the person's own passages. Free when the files
    have not changed since the last ones were written; otherwise one small
    model call, charged to their own allowance."""
    principal = _person(request)
    ws = await _sheet(principal)
    if ws is None:
        return {"suggestions": []}
    record = await self_serve.record_for(ws)
    files = record.get("files") or {}
    if not files:
        return {"suggestions": []}
    kept = suggestions.stored(record)
    if kept:
        return {"suggestions": kept}
    app_state = get_app_state(request)
    spend = await sheet_budget.meter_for(ws, app_state.spend)
    await _enforce_budget(spend)
    registry = get_registry(request)
    corpus = tenancy.registry_namespace(ws)
    await bring_keyword_copy_up_to_date(registry, corpus, await sheet_version(ws))
    passages = await suggestions.sample_passages(registry.get(corpus).sparse_index,
                                                 sorted(files))
    with usage_scope() as usage:
        questions = await suggestions.write_questions(registry.llm, passages)
    if usage:
        await spend.add(estimate_usage_cost(usage.by_model))
    if questions:
        # Re-read: an upload or deletion may have landed during the call, and
        # its files must not be overwritten by this request's older copy.
        latest = await self_serve.record_for(ws)
        if suggestions.files_key(latest.get("files") or {}) == suggestions.files_key(files):
            suggestions.keep(latest, questions)
            await self_serve.save(ws, latest)
    logger.info("self_serve_suggestions", workspace_id=ws.id, passages=len(passages),
                questions=len(questions))
    return {"suggestions": questions}


@router.delete("/me/sheet/documents")
async def delete_my_documents(request: Request) -> dict[str, Any]:
    """Every file on the person's sheet, from both searches, with its cached
    answers. The sheet itself stays, empty, so they can start again."""
    principal = _person(request)
    ws = await _sheet(principal)
    if ws is None:
        return {"removed_files": 0, "removed_passages": 0}
    audit.note(request, "sheet.clear", sheet=ws.name)
    registry = get_registry(request)
    corpus = tenancy.registry_namespace(ws)
    await bring_keyword_copy_up_to_date(registry, corpus, await sheet_version(ws))
    components = registry.get(corpus)
    record = await self_serve.record_for(ws)
    listed = {str(r["source"]) for r in components.sparse_index.sources()} \
        if components.sparse_index else set()
    sources = sorted(listed | set(record.get("files") or {}))
    removed = 0
    for source in sources:
        removed += await components.indexer.delete_document(document_id(source))
    await sheet_changed(registry, corpus, ws, get_app_state(request).cache)
    record["files"] = {}
    await self_serve.save(ws, record)
    logger.info("self_serve_sheet_cleared", workspace_id=ws.id, files=len(sources),
                passages=removed)
    return {"removed_files": len(sources), "removed_passages": removed}
