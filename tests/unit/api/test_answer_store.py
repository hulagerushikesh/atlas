"""E5.2: the answer cache shared across servers, on Firestore."""

from __future__ import annotations

import datetime as dt
import time
from typing import Any

import pytest

from atlas.api.answer_store import FirestoreAnswerStore, _prefix
from atlas.api.app import _shared_answers
from atlas.api.cache import QueryCache


class _Snap:
    def __init__(self, id_: str, data: dict[str, Any] | None) -> None:
        self.id, self._data, self.exists = id_, data, data is not None

    def to_dict(self) -> dict[str, Any] | None:
        return self._data


class _Doc:
    def __init__(self, db: _Db, id_: str) -> None:
        self.db, self.id = db, id_

    async def get(self) -> _Snap:
        return _Snap(self.id, self.db.rows.get(self.id))

    async def set(self, data: dict[str, Any]) -> None:
        self.db.rows[self.id] = data


class _Query:
    def __init__(self, db: _Db, prefix: str | None = None) -> None:
        self.db, self.prefix = db, prefix

    def where(self, filter: Any) -> _Query:  # noqa: A002 -- Firestore's own name
        return _Query(self.db, filter.value)

    def select(self, _: list[str]) -> _Query:
        return self

    async def stream(self) -> Any:
        for k, v in list(self.db.rows.items()):
            if self.prefix is None or v["prefix"] == self.prefix:
                yield _Snap(k, v)


class _Col(_Query):
    def document(self, id_: str) -> _Doc:
        return _Doc(self.db, id_)


class _Batch:
    def __init__(self, db: _Db) -> None:
        self.db = db
        self.ops: list[str] = []

    def delete(self, doc: _Doc) -> None:
        self.ops.append(doc.id)

    async def commit(self) -> None:
        for k in self.ops:
            self.db.rows.pop(k, None)


class _Db:
    """The slice of firestore.AsyncClient the store uses, in memory."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = {}

    def collection(self, _: str) -> _Col:
        return _Col(self)

    def batch(self) -> _Batch:
        return _Batch(self)


def _servers() -> tuple[QueryCache, QueryCache, _Db]:
    db = _Db()
    return (QueryCache(redis_client=FirestoreAnswerStore(client=db)),
            QueryCache(redis_client=FirestoreAnswerStore(client=db)), db)


async def test_an_answer_written_by_one_server_is_read_by_another() -> None:
    a, b, _ = _servers()
    await a.set("How do I read a CSV?", {"answer": "read_csv [1]"}, "duckdb", None, "v1")
    assert await b.get("how do i read a csv", "duckdb", None, "v1") == {"answer": "read_csv [1]"}
    assert await b.get("how do i read a csv", "duckdb", None, "v2") is None   # sheet changed


async def test_an_expired_answer_is_a_miss_before_firestore_deletes_it() -> None:
    db = _Db()
    store = FirestoreAnswerStore(client=db)
    await store.setex("atlas:query:s:q", 60, "{}")
    db.rows["atlas:query:s:q"]["expires_at"] = dt.datetime.fromtimestamp(time.time() - 1, dt.UTC)
    assert await store.get("atlas:query:s:q") is None


async def test_dropping_a_sheet_drops_its_answers_on_every_server() -> None:
    a, b, db = _servers()
    await a.set("q1", {"x": 1}, "duckdb")
    await a.set("q2", {"x": 2}, "hr")
    await b.invalidate_namespace("duckdb")
    assert len(db.rows) == 1 and next(iter(db.rows.values()))["prefix"] == _prefix(
        next(iter(db.rows)))
    fresh = QueryCache(redis_client=FirestoreAnswerStore(client=db))
    assert await fresh.get("q1", "duckdb") is None and await fresh.get("q2", "hr") == {"x": 2}


async def test_only_prefix_patterns_are_understood() -> None:
    with pytest.raises(ValueError):
        await FirestoreAnswerStore(client=_Db()).keys("atlas:*:x")


def test_the_store_is_chosen_only_when_asked(monkeypatch: pytest.MonkeyPatch) -> None:
    class S:
        auth_firestore_project = "p"

    monkeypatch.delenv("ANSWER_CACHE_STORE", raising=False)
    assert _shared_answers(None, S()) is None  # type: ignore[arg-type]
    monkeypatch.setenv("ANSWER_CACHE_STORE", "firestore")
    assert isinstance(_shared_answers(None, S()), FirestoreAnswerStore)  # type: ignore[arg-type]
    redis = object()
    assert _shared_answers(redis, S()) is redis  # type: ignore[arg-type]
