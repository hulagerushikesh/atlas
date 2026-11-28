"""Backup and restore drill (E5.4), against a real in-memory Qdrant."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, PointStruct, VectorParams

from atlas import backup
from atlas.backup import (
    BackupError,
    LocalStore,
    drill_firestore,
    drill_qdrant,
    dump_collection,
    restore_collection,
    run_dump,
    verify_restored,
)

DIM = 8


def _sheet(client: QdrantClient, name: str, n: int) -> None:
    rng = random.Random(name)
    client.create_collection(name, vectors_config=VectorParams(size=DIM, distance=Distance.COSINE))
    client.create_payload_index(name, "doc_id", field_schema=PayloadSchemaType.KEYWORD)
    client.upsert(name, [
        PointStruct(
            id=f"00000000-0000-0000-0000-{i:012d}",
            vector=[rng.uniform(-1, 1) for _ in range(DIM)],
            payload={"content": f"passage {i} — é", "doc_id": f"d{i % 3}", "acl": ["all"]},
        )
        for i in range(n)
    ])


@pytest.fixture
def client() -> QdrantClient:
    c = QdrantClient(":memory:")
    _sheet(c, "atlas_a", 300)  # more than one scroll page
    _sheet(c, "atlas_b", 5)
    return c


def test_dump_then_restore_gives_back_every_passage(client: QdrantClient) -> None:
    meta, blob = dump_collection(client, "atlas_a")
    assert meta["points"] == 300 and meta["size"] == DIM and meta["distance"] == "Cosine"
    # Local Qdrant keeps no payload indexes, so carrying them over is checked
    # by the live drill (verify_restored reports any that did not come back).
    assert restore_collection(client, meta, blob, "drill__atlas_a") == 300
    assert verify_restored(client, meta, blob, "drill__atlas_a") == []


def test_restore_never_overwrites(client: QdrantClient) -> None:
    meta, blob = dump_collection(client, "atlas_b")
    with pytest.raises(BackupError, match="refusing"):
        restore_collection(client, meta, blob, "atlas_a")
    assert client.count("atlas_a").count == 300


def test_verify_notices_a_lost_passage(client: QdrantClient) -> None:
    meta, blob = dump_collection(client, "atlas_b")
    restore_collection(client, meta, blob, "drill__atlas_b")
    client.delete("drill__atlas_b", points_selector=["00000000-0000-0000-0000-000000000000"])
    problems = verify_restored(client, meta, blob, "drill__atlas_b")
    assert any("4 passages restored, dump has 5" in p for p in problems)
    assert any("missing" in p for p in problems)


def test_verify_notices_changed_text(client: QdrantClient) -> None:
    meta, blob = dump_collection(client, "atlas_b")
    restore_collection(client, meta, blob, "drill__atlas_b")
    client.set_payload("drill__atlas_b", {"acl": ["nobody"]},
                       points=["00000000-0000-0000-0000-000000000000"])
    assert any("access list differs" in p
               for p in verify_restored(client, meta, blob, "drill__atlas_b"))


def test_drill_restores_checks_and_leaves_nothing(client: QdrantClient, tmp_path: Path) -> None:
    store = LocalStore(tmp_path)
    manifest = run_dump(client, store, now=datetime(2026, 11, 28, 21, 30, tzinfo=UTC))
    assert manifest["collections"] == {"atlas_a": 300, "atlas_b": 5}
    report = drill_qdrant(client, store)
    assert report["problems"] == [] and report["stamp"] == "2026-11-28T2130Z"
    assert sorted(c.name for c in client.get_collections().collections) == ["atlas_a", "atlas_b"]


def test_drill_uses_newest_finished_dump(client: QdrantClient, tmp_path: Path) -> None:
    store = LocalStore(tmp_path)
    run_dump(client, store, now=datetime(2026, 11, 27, tzinfo=UTC))
    run_dump(client, store, now=datetime(2026, 11, 28, tzinfo=UTC))
    # A later dump that died before its manifest is not a backup.
    (tmp_path / "2026-11-29T0000Z" / "qdrant").mkdir(parents=True)
    assert drill_qdrant(client, store)["stamp"] == "2026-11-28T0000Z"


def test_drill_cleans_up_when_a_restore_fails(client: QdrantClient, tmp_path: Path,
                                              monkeypatch: pytest.MonkeyPatch) -> None:
    store = LocalStore(tmp_path)
    run_dump(client, store)

    def broken(*_: Any) -> list[str]:
        raise RuntimeError("network gone")

    monkeypatch.setattr(backup, "verify_restored", broken)
    report = drill_qdrant(client, store)
    assert len(report["problems"]) == 2 and "network gone" in report["problems"][0]
    assert sorted(c.name for c in client.get_collections().collections) == ["atlas_a", "atlas_b"]


def test_dump_skips_a_left_over_drill(client: QdrantClient, tmp_path: Path) -> None:
    meta, blob = dump_collection(client, "atlas_b")
    restore_collection(client, meta, blob, "drill__atlas_b")
    assert "drill__atlas_b" not in run_dump(client, LocalStore(tmp_path))["collections"]


def test_no_backup_is_a_problem_not_a_pass(client: QdrantClient, tmp_path: Path) -> None:
    assert drill_qdrant(client, LocalStore(tmp_path))["problems"] == [
        "no finished backup to restore"]


# ── Firestore, with stand-ins for Google's clients ───────────────────────────


class _Doc:
    def __init__(self, subs: dict[str, list[Any]] | None = None, exists: bool = True) -> None:
        self._subs, self._exists = subs or {}, exists

    def get(self) -> Any:
        return SimpleNamespace(exists=self._exists)

    def collections(self) -> list[Any]:
        return [_Col(k, v) for k, v in self._subs.items()]


class _Col:
    def __init__(self, id: str, docs: list[_Doc]) -> None:
        self.id, self._docs = id, docs

    def list_documents(self) -> list[_Doc]:
        return self._docs


class _Db:
    def __init__(self, cols: dict[str, list[_Doc]]) -> None:
        self._cols = cols

    def collections(self) -> list[_Col]:
        return [_Col(k, v) for k, v in self._cols.items()]


class _Op:
    def __init__(self, fail: bool = False) -> None:
        self._fail = fail

    def result(self, timeout: float) -> None:
        if self._fail:
            raise RuntimeError("restore failed")


class _Admin:
    def __init__(self, backups: list[Any], fail: bool = False) -> None:
        self._backups, self._fail = backups, fail
        self.restored: list[str] = []
        self.deleted: list[str] = []

    def list_backups(self, parent: str) -> Any:
        return SimpleNamespace(backups=self._backups)

    def restore_database(self, request: dict[str, str]) -> _Op:
        self.restored.append(request["database_id"])
        return _Op(self._fail)

    def delete_database(self, name: str) -> _Op:
        self.deleted.append(name.rsplit("/", 1)[1])
        return _Op()


def _backup(day: int) -> Any:
    return SimpleNamespace(
        name=f"b{day}", database="projects/p/databases/(default)",
        state=SimpleNamespace(name="READY"), snapshot_time=datetime(2026, 11, day, tzinfo=UTC),
    )


def _live() -> _Db:
    # A phantom parent (only a subcollection) is walked but not counted.
    return _Db({"orgs": [_Doc(), _Doc()],
                "audit": [_Doc({"audit_entries": [_Doc(), _Doc(), _Doc()]}, exists=False)]})


def test_firestore_drill_restores_newest_counts_and_deletes() -> None:
    admin = _Admin([_backup(27), _backup(28)])
    report = drill_firestore("p", admin=admin, client_for=lambda _db: _live(),
                             now=datetime(2026, 11, 29, 9, 5, tzinfo=UTC))
    assert report["problems"] == []
    assert report["restored"] == {"orgs": 2, "audit/*/audit_entries": 3}
    assert admin.restored == admin.deleted == ["drill-20261129-0905"]


def test_firestore_drill_notices_a_missing_collection() -> None:
    dbs = {"(default)": _live()}
    report = drill_firestore("p", admin=_Admin([_backup(28)]),
                             client_for=lambda db: dbs.get(db, _Db({"orgs": [_Doc()]})))
    assert report["problems"] == [
        "Firestore audit/*/audit_entries: in the live database, not in the backup"]


def test_firestore_drill_deletes_scratch_even_when_restore_fails() -> None:
    admin = _Admin([_backup(28)], fail=True)
    with pytest.raises(RuntimeError):
        drill_firestore("p", admin=admin, client_for=lambda _db: _live())
    assert admin.deleted == admin.restored


def test_firestore_drill_without_a_backup_says_so() -> None:
    admin = _Admin([])
    report = drill_firestore("p", admin=admin, client_for=lambda _db: _live())
    assert "no Firestore backup yet" in report["problems"][0] and admin.restored == []


def test_manifest_is_written_last(client: QdrantClient, tmp_path: Path) -> None:
    order: list[str] = []
    store = LocalStore(tmp_path)
    real_put = store.put
    store.put = lambda path, data: (order.append(path), real_put(path, data))  # type: ignore[method-assign]
    run_dump(client, store)
    assert order[-1].endswith("manifest.json") and len(order) == 5
    assert json.loads((tmp_path / order[-1]).read_bytes())["collections"]["atlas_b"] == 5
