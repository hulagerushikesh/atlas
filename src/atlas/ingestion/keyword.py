"""
Keyword search inside the database (E5.1).

Why this exists beside BM25SparseIndex:
    The in-memory BM25 index is a copy of every passage held by each server.
    A server that starts, or that sees another server change a sheet, first
    scrolls the whole collection out of Qdrant and rebuilds it (`reconcile_
    sparse`), and until then it refuses or searches an old copy. More
    servers means more copies to keep in step; a bigger sheet means a longer
    rebuild on every one of them.

    Here the keyword half lives in Qdrant too, as a second collection per
    sheet (`<collection>__kw`) holding a sparse vector per passage. Qdrant
    applies the IDF weighting itself (`Modifier.IDF`), so the ranking is
    BM25 over the whole sheet without any server holding the statistics. A
    write is visible to every server at once, and a new server searches on
    its first request.

Scoring:
    Same tokens as the in-memory index (`_tokenize`), hashed to 32-bit term
    ids. A passage's weight per term is BM25's saturated term frequency,
    tf·(k1+1) / (tf + k1·(1−b+b·len/avg_len)); a query sends each of its
    terms once, with weight 1. Qdrant multiplies by IDF and sums. avg_len is
    a fixed constant rather than the sheet's measured mean, which is the one
    departure from rank-bm25: it keeps a passage's vector independent of
    every other passage, so writing one never means rewriting the rest.

What servers still keep:
    A small listing per sheet (source, type, document, access list of each
    passage, no text), read from this collection when the sheet's version
    changes, for the corpus pane and the answer cache's access tokens. It is
    derived and disposable; nothing is searched from it.
"""

from __future__ import annotations

import asyncio
import hashlib
from collections import Counter
from typing import Any

import structlog
from qdrant_client import AsyncQdrantClient
from qdrant_client.http.exceptions import UnexpectedResponse
from qdrant_client.models import (
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    Modifier,
    PayloadSchemaType,
    PointIdsList,
    PointStruct,
    Range,
    SparseVector,
    SparseVectorParams,
)

from atlas.access import ACL_FIELD, readable
from atlas.ingestion.sparse import _tokenize, corpus_entry
from atlas.interfaces.document import Chunk
from atlas.interfaces.index import BaseIndex, IndexStats

logger = structlog.get_logger(__name__)

SUFFIX = "__kw"
VECTOR = "bm25"
# rank-bm25's k1 and b. AVG_LEN is the measured mean passage length in tokens
# (2026-11-30: 71 on duckdb, 77 on default; the chunker's size sets it).
K1, B, AVG_LEN = 1.5, 0.75, 75.0
_BATCH = 128
_LISTED = ["source", "doc_type", "doc_id", ACL_FIELD]


def keyword_collection(collection: str) -> str:
    return f"{collection}{SUFFIX}"


def term_id(token: str) -> int:
    return int.from_bytes(hashlib.blake2b(token.encode(), digest_size=4).digest(), "little")


def passage_vector(text: str) -> SparseVector:
    """BM25's saturated term frequency per term; colliding ids add up."""
    counts = Counter(_tokenize(text))
    length = sum(counts.values())
    norm = K1 * (1 - B + B * length / AVG_LEN)
    weights: dict[int, float] = {}
    for token, tf in counts.items():
        i = term_id(token)
        weights[i] = weights.get(i, 0.0) + tf * (K1 + 1) / (tf + norm)
    return SparseVector(indices=list(weights), values=list(weights.values()))


def query_vector(text: str) -> SparseVector:
    ids = sorted({term_id(t) for t in _tokenize(text)})
    return SparseVector(indices=ids, values=[1.0] * len(ids))


def _missing(exc: Exception) -> bool:
    """The collection does not exist: Qdrant says 404, local mode says so in words."""
    if isinstance(exc, UnexpectedResponse):
        return exc.status_code == 404
    return "not found" in str(exc)


def _by_doc(doc_id: str) -> Filter:
    return Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id))])


class QdrantKeywordIndex(BaseIndex):
    """The keyword half of a sheet, searched in Qdrant. Same surface as
    BM25SparseIndex, so the indexer, the registry and the routes take either."""

    stateless = True

    def __init__(self, client: AsyncQdrantClient, collection: str) -> None:
        self._client = client
        self.collection = keyword_collection(collection)
        self._ready = False
        self._lock = asyncio.Lock()
        self._listing: list[dict[str, Any]] = []
        self._listed = False

    # ── Writes ────────────────────────────────────────────────────────────────

    async def ensure(self) -> None:
        if self._ready:
            return
        async with self._lock:
            if self._ready:
                return
            if not await self._client.collection_exists(self.collection):
                try:
                    await self._client.create_collection(
                        self.collection, vectors_config={},
                        sparse_vectors_config={VECTOR: SparseVectorParams(modifier=Modifier.IDF)})
                except UnexpectedResponse as exc:
                    if exc.status_code != 409:      # another server made it first
                        raise
                for field, kind in (("doc_id", PayloadSchemaType.KEYWORD),
                                    (ACL_FIELD, PayloadSchemaType.KEYWORD),
                                    ("chunk_index", PayloadSchemaType.INTEGER)):
                    await self._client.create_payload_index(self.collection, field, kind)
                logger.info("keyword_collection_created", collection=self.collection)
            self._ready = True

    async def upsert(self, chunks: list[Chunk]) -> int:
        if not chunks:
            return 0
        await self.ensure()
        points = [PointStruct(id=c.id, vector={VECTOR: passage_vector(c.content)}, payload={
            "content": c.content, "content_hash": c.metadata.content_hash,
            **c.metadata.model_dump()}) for c in chunks]
        for i in range(0, len(points), _BATCH):
            await self._client.upsert(self.collection, points[i:i + _BATCH], wait=True)
        self._listed = False
        return len(points)

    async def delete(self, chunk_ids: list[str]) -> int:
        if not chunk_ids:
            return 0
        await self.ensure()
        await self._client.delete(self.collection, PointIdsList(points=list(chunk_ids)), wait=True)
        self._listed = False
        return len(chunk_ids)

    async def delete_document(self, doc_id: str) -> int:
        await self.ensure()
        await self._client.delete(self.collection, FilterSelector(filter=_by_doc(doc_id)),
                                  wait=True)
        self._listed = False
        return 1

    async def prune_document(self, doc_id: str, chunk_count: int) -> int:
        await self.ensure()
        stale = Filter(must=[FieldCondition(key="doc_id", match=MatchValue(value=doc_id)),
                             FieldCondition(key="chunk_index", range=Range(gte=chunk_count))])
        await self._client.delete(self.collection, FilterSelector(filter=stale), wait=True)
        self._listed = False
        return 0

    async def set_document_acl(self, doc_id: str, acl: list[str]) -> int:
        await self.ensure()
        await self._client.set_payload(self.collection, {ACL_FIELD: list(acl)},
                                       points=_by_doc(doc_id), wait=True)
        self._listed = False
        return 1

    async def replace_all(self, entries: list[dict[str, Any]]) -> int:
        raise NotImplementedError("the keyword collection is written by the indexer, not copied")

    # ── Reads ─────────────────────────────────────────────────────────────────

    async def search_async(self, query: str, top_k: int,
                           access: frozenset[str] | None = None
                           ) -> list[tuple[dict[str, Any], float]]:
        """[(entry, score)] best first, the same rows BM25SparseIndex.search gives."""
        vector = query_vector(query)
        if not vector.indices:
            return []
        query_filter = None
        if access is not None:
            from qdrant_client.models import MatchAny  # noqa: PLC0415

            query_filter = Filter(must=[FieldCondition(key=ACL_FIELD,
                                                       match=MatchAny(any=sorted(access)))])
        try:
            response = await self._client.query_points(
                self.collection, query=vector, using=VECTOR, limit=top_k,
                with_payload=True, query_filter=query_filter)
        except (UnexpectedResponse, ValueError) as exc:
            if _missing(exc):                       # nothing indexed into this sheet yet
                return []
            raise
        return [(corpus_entry(str(p.id), p.payload or {}), float(p.score))
                for p in response.points]

    async def refresh(self) -> None:
        """Re-read the listing (no text) after the sheet changed."""
        rows: list[dict[str, Any]] = []
        offset = None
        try:
            while True:
                points, offset = await self._client.scroll(
                    self.collection, limit=1000, offset=offset,
                    with_payload=_LISTED, with_vectors=False)
                rows.extend(p.payload or {} for p in points)
                if offset is None:
                    break
        except (UnexpectedResponse, ValueError) as exc:
            if not _missing(exc):
                raise
            rows = []
        self._listing, self._listed = rows, True

    @property
    def listed(self) -> bool:
        return self._listed

    def chunk_count(self) -> int:
        return len(self._listing)

    def sources(self, access: frozenset[str] | None = None,
                synced: frozenset[str] = frozenset()) -> list[dict[str, Any]]:
        counts: dict[str, dict[str, Any]] = {}
        for meta in self._listing:
            if not readable(meta.get(ACL_FIELD), access):
                continue
            row = counts.get(meta["source"])
            if row is None:
                row = counts[meta["source"]] = {
                    "source": meta["source"], "doc_type": meta["doc_type"], "chunks": 0,
                    "synced": meta.get("doc_id") in synced}
            row["chunks"] += 1
        return list(counts.values())

    def acl_tokens(self) -> frozenset[str]:
        return frozenset(t for m in self._listing for t in m.get(ACL_FIELD) or ())

    async def stats(self) -> IndexStats:
        return IndexStats(total_chunks=len(self._listing), collection_name=self.collection,
                          index_type="sparse")
