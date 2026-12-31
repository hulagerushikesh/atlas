"""
P1: strangers try Atlas on their own files (docs/p1-own-documents.md, D16).

A stranger's first Google sign-in makes a personal organisation of one, with
them as its admin and one sheet in it. Being an ordinary organisation, it
gets every isolation check E1 built, unchanged. What is new lives here: the
switch, the per-person limits (one sheet, files, pages, one upload a minute)
and the count of self-serve sheets, which the free search database bounds.

Pages are estimated before anything is indexed, from the bytes (PDF page
count, or characters / 3,000 for text), so a file that would take a sheet
past its limit is refused by name instead of half-indexed. The per-sheet
record keeps each file's estimate, so deleting a file gives its pages back.
"""

from __future__ import annotations

import io
import math
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import structlog
from pydantic_settings import BaseSettings, SettingsConfigDict

from atlas.api import funnel, tenancy

logger = structlog.get_logger(__name__)
_ENV_FILE = Path(__file__).parent.parent.parent.parent / ".env"


class SelfServeConfig(BaseSettings):
    """The switch and the limits (D16). Kept here rather than in atlas.config,
    whose changes the release gate treats as answer changes: none of these
    can change an answer."""

    model_config = SettingsConfigDict(env_prefix="SELF_SERVE_", env_file=_ENV_FILE,
                                      extra="ignore")

    # Off means today's behaviour: a personal address with no invitation is refused.
    enabled: bool = False
    person_daily_inr: float = 2.0     # each person's sheet
    pool_daily_inr: float = 5.0       # all self-serve people together
    max_sheets: int = 50              # room in the free search database
    max_files: int = 20               # per sheet
    max_pages: int = 100              # per sheet, estimated before indexing
    max_file_bytes: int = 10 * 1024 * 1024
    upload_interval_s: int = 60       # one upload a minute per sheet
    idle_days: int = 30               # files deleted this long after the last question
    # The organisation whose admin overview shows the strangers' numbers
    # (funnel.py): the owner's. Empty shows them nowhere.
    owner_org: str = ""

PERSONAL_PREFIX = "orgp"
SHEET_NAME = "my-documents"
KIND = "self_serve_sheet"
CHARS_PER_PAGE = 3000

_config = SelfServeConfig()


def configure(cfg: SelfServeConfig) -> None:
    global _config
    _config = cfg


def config() -> SelfServeConfig:
    return _config


def is_personal(org_id: str) -> bool:
    return org_id.startswith(PERSONAL_PREFIX + "_")


class OneSheetOnly(ValueError):
    """A personal organisation already has its sheet."""


# ── pure decisions (tested) ───────────────────────────────────────────────────


def estimate_pages(name: str, body: bytes) -> int:
    """Pages a file will count as: PDF pages, else characters / 3,000."""
    if Path(name).suffix.lower() == ".pdf":
        try:
            import pypdf

            return max(1, len(pypdf.PdfReader(io.BytesIO(body)).pages))
        except Exception:
            return 1  # the loader will report an unreadable PDF itself
    return max(1, math.ceil(len(body.decode("utf-8", errors="replace")) / CHARS_PER_PAGE))


@dataclass
class UploadPlan:
    accepted: list[str] = field(default_factory=list)
    rejected: list[tuple[str, str]] = field(default_factory=list)   # (file, reason)
    files: dict[str, int] = field(default_factory=dict)              # file -> pages, after


def plan_upload(existing: dict[str, int], incoming: list[tuple[str, int, int]],
                cfg: SelfServeConfig) -> UploadPlan:
    """Which of *incoming* (name, bytes, pages) fit a sheet holding *existing*.

    A file with a name the sheet already has replaces it, so its old pages
    are given back before the new ones are counted."""
    plan = UploadPlan(files=dict(existing))
    for name, size, pages in incoming:
        if size > cfg.max_file_bytes:
            plan.rejected.append((name, f"over the {cfg.max_file_bytes // (1024 * 1024)} MB "
                                        "limit for one file"))
            continue
        others = {k: v for k, v in plan.files.items() if k != name}
        if name not in plan.files and len(others) >= cfg.max_files:
            plan.rejected.append((name, f"your sheet already has its {cfg.max_files} files; "
                                        "delete one to add another"))
            continue
        used = sum(others.values())
        if used + pages > cfg.max_pages:
            plan.rejected.append((name, f"about {pages} pages would take your sheet past its "
                                        f"{cfg.max_pages}-page limit ({used} used)"))
            continue
        plan.files[name] = pages
        plan.accepted.append(name)
    return plan


def wait_seconds(record: dict[str, Any], cfg: SelfServeConfig, now: float) -> int:
    """Seconds until this sheet may upload again; 0 when it may now."""
    last = float(record.get("last_upload_at") or 0.0)
    if last <= 0:
        return 0
    return max(0, math.ceil(last + cfg.upload_interval_s - now))


# ── the store ────────────────────────────────────────────────────────────────


async def sheet_count(store: tenancy.TenancyStore) -> int:
    """Places taken. A sheet that was emptied gave its place up (``released``)."""
    return sum(not r.get("released") for r in await store.list_records(KIND))


async def take_place_back(record: dict[str, Any]) -> bool:
    """Before files go back onto an emptied sheet: False when every place is
    taken. The caller saves the record."""
    if record.get("released"):
        if await sheet_count(tenancy.get_tenancy()) >= _config.max_sheets:
            logger.warning("self_serve_full", max_sheets=_config.max_sheets)
            return False
        del record["released"]
    return True


async def record_for(ws: tenancy.Workspace) -> dict[str, Any]:
    return await tenancy.get_tenancy().get_record(KIND, ws.id) or {
        "workspace_id": ws.id, "files": {}, "last_upload_at": 0.0}


async def save(ws: tenancy.Workspace, record: dict[str, Any]) -> None:
    await tenancy.get_tenancy().put_record(KIND, ws.id, ws.org_id, record)


async def create_sheet(store: tenancy.TenancyStore, org_id: str) -> tenancy.Workspace | None:
    """The personal organisation's one sheet; None when every self-serve
    sheet is taken. Two sign-ups at the same moment can each see room for
    one, so the total can run over by the number of simultaneous sign-ups."""
    if await store.list_workspaces(org_id):
        raise OneSheetOnly(org_id)
    if await sheet_count(store) >= _config.max_sheets:
        logger.warning("self_serve_full", max_sheets=_config.max_sheets)
        return None
    ws = await store.create_workspace(org_id, SHEET_NAME)
    await store.put_record(KIND, ws.id, org_id, {
        "workspace_id": ws.id, "files": {}, "last_upload_at": 0.0, "created_at": time.time()})
    logger.info("self_serve_sheet_created", org_id=org_id, workspace_id=ws.id)
    return ws


async def open_personal(store: tenancy.TenancyStore, email: str, name: str) -> tenancy.User:
    """A stranger's first sign-in: their own organisation, and its sheet if
    there is room. Signing in works even when there is not."""
    org = await store.create_org(f"Personal: {email}",
                                 org_id=tenancy._new_id(PERSONAL_PREFIX))
    user = await store.create_user(org.id, email, name)
    await store.put_subject(tenancy.Subject(kind="user", id=user.id, org_id=org.id,
                                            org_admin=True))
    await create_sheet(store, org.id)
    await funnel.signed_up(org.id)
    logger.info("user_joined", org_id=org.id, via="self_serve")
    return user


async def forget_file(ws: tenancy.Workspace, source: str) -> None:
    """Give a deleted file's pages back to its personal sheet, and after the
    last one its place too."""
    if not is_personal(ws.org_id):
        return
    record = await record_for(ws)
    if record["files"].pop(source, None) is not None:
        if not record["files"]:
            record["released"] = True
        await save(ws, record)
