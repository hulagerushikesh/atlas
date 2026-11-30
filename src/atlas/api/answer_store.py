"""
The shared answer cache's second level, in Firestore (E5.2).

QueryCache already has a shared level: anything that speaks Redis's get /
setex / keys / delete. Production runs without Redis (REDIS_URL is empty:
a Redis instance would cost more than the rest of the deployment), so each
server kept answers only in its own memory. A question answered on one
server was paid for again on the other, and a new server started empty.

This is that same shared level backed by the Firestore database the
deployment already has: one document per answer, `atlas_answer_cache/{key}`,
holding the serialised answer, the key's sheet prefix (so a sheet's answers
can be dropped together) and an expiry. A Firestore TTL policy on
`expires_at` deletes old documents; until it does, a read past the expiry is
treated as a miss, so an answer never outlives its TTL by Firestore's delay.

Correctness does not rest on invalidation: the key holds the sheet's version
(E2.3), so after any change to a sheet's documents no server can reach an
older answer. Dropping a sheet's entries is housekeeping.

Every failure surfaces as an exception, which QueryCache already catches and
logs per call: a cache that cannot be reached must never fail a question.
"""

from __future__ import annotations

import datetime as dt
import time
from typing import Any

COLLECTION = "atlas_answer_cache"
_BATCH = 400


def _prefix(key: str) -> str:
    """`atlas:query:<sheet hash>:` from `atlas:query:<sheet hash>:<question hash>`."""
    return key[: key.rfind(":") + 1]


class FirestoreAnswerStore:
    """The four Redis calls QueryCache makes, on Firestore."""

    def __init__(self, project: str | None = None, client: Any = None,
                 collection: str = COLLECTION) -> None:
        self._project = project
        self._client = client
        self._collection = collection

    def _col(self) -> Any:
        if self._client is None:
            from google.cloud import firestore  # noqa: PLC0415 — optional dependency

            self._client = firestore.AsyncClient(project=self._project)
        return self._client.collection(self._collection)

    async def ping(self) -> bool:
        """For /health: one read of a document that never exists."""
        await self._col().document("_ping").get()
        return True

    async def get(self, key: str) -> str | None:
        snap = await self._col().document(key).get()
        if not snap.exists:
            return None
        data = snap.to_dict() or {}
        expires = data.get("expires_at")
        if expires is not None and expires.timestamp() <= time.time():
            return None
        value = data.get("value")
        return value if isinstance(value, str) else None

    async def setex(self, key: str, ttl_seconds: int, value: str) -> None:
        expires = dt.datetime.fromtimestamp(time.time() + ttl_seconds, dt.UTC)
        await self._col().document(key).set(
            {"value": value, "prefix": _prefix(key), "expires_at": expires})

    async def keys(self, pattern: str) -> list[str]:
        """Only the `<prefix>*` patterns QueryCache sends."""
        if not pattern.endswith("*") or "*" in pattern[:-1]:
            raise ValueError(f"unsupported pattern {pattern!r}")
        prefix = pattern[:-1]
        col = self._col()
        if prefix.count(":") == 3:              # one sheet: an equality query
            from google.cloud.firestore_v1.base_query import FieldFilter  # noqa: PLC0415

            query = col.where(filter=FieldFilter("prefix", "==", prefix))
        else:                                   # everything Atlas stored
            query = col
        return [s.id async for s in query.select([]).stream() if s.id.startswith(prefix)]

    async def delete(self, *keys: str) -> int:
        col = self._col()
        for i in range(0, len(keys), _BATCH):
            batch = self._client.batch()
            for key in keys[i:i + _BATCH]:
                batch.delete(col.document(key))
            await batch.commit()
        return len(keys)
