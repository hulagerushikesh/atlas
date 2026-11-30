"""E5.1: keyword search served by Qdrant's sparse vectors, not a per-server copy."""

from __future__ import annotations

import uuid

import pytest
from qdrant_client import AsyncQdrantClient

from atlas.api.namespaces import collection_to_namespace
from atlas.ingestion.keyword import (
    QdrantKeywordIndex,
    keyword_collection,
    passage_vector,
    query_vector,
    term_id,
)
from atlas.ingestion.sparse import BM25SparseIndex
from atlas.interfaces.document import Chunk, ChunkMetadata, DocumentType

TEXTS = {
    "csv": "Use read_csv to load a CSV file into DuckDB; read_csv detects the delimiter.",
    "parquet": "DuckDB reads Parquet files with read_parquet and writes them with COPY.",
    "trigger": "DuckDB does not support CREATE TRIGGER; use application logic instead.",
}


def _chunk(key: str, doc: str | None = None, index: int = 0,
           acl: list[str] | None = None) -> Chunk:
    text = TEXTS[key]
    return Chunk(
        id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{key}-{index}")),
        content=text,
        metadata=ChunkMetadata(doc_id=doc or key, source=f"{key}.md", doc_type=DocumentType.TEXT,
                               chunk_index=index, start_char=0, end_char=len(text),
                               content_hash=f"h-{key}", acl=acl or ["public"]),
    )


@pytest.fixture
async def index() -> QdrantKeywordIndex:
    kw = QdrantKeywordIndex(AsyncQdrantClient(location=":memory:"), "atlas_test")
    await kw.upsert([_chunk(k) for k in TEXTS])
    return kw


def test_vectors_saturate_and_queries_count_each_term_once() -> None:
    once, thrice = passage_vector("csv"), passage_vector("csv csv csv")
    assert once.indices == thrice.indices == [term_id("csv")]
    assert once.values[0] < thrice.values[0] < 2.5          # bounded by k1 + 1
    q = query_vector("csv CSV csv")
    assert q.indices == [term_id("csv")] and q.values == [1.0]


async def test_the_passage_with_the_words_ranks_first(index: QdrantKeywordIndex) -> None:
    hits = await index.search_async("how do I read a CSV file", 3)
    assert hits[0][0]["content"] == TEXTS["csv"]
    assert hits[0][0]["metadata"]["source"] == "csv.md"


async def test_it_ranks_like_the_in_memory_index(index: QdrantKeywordIndex, tmp_path) -> None:  # noqa: ANN001
    bm25 = BM25SparseIndex(persist_path=tmp_path / "bm25.json")
    await bm25.upsert([_chunk(k) for k in TEXTS])
    for q in ("create trigger", "parquet files", "read_csv delimiter"):
        mine = [e["chunk_id"] for e, _ in await index.search_async(q, 1)]
        theirs = [e["chunk_id"] for e, _ in bm25.search(q, 1)]
        assert mine == theirs, q


async def test_access_is_filtered_inside_the_search(index: QdrantKeywordIndex) -> None:
    await index.upsert([_chunk("trigger", acl=["group:hr"])])
    assert await index.search_async("create trigger", 3, frozenset({"nobody"})) == []
    found = await index.search_async("create trigger", 3, frozenset({"group:hr"}))
    assert [e["content"] for e, _ in found] == [TEXTS["trigger"]]


async def test_writes_reach_every_reader_at_once(index: QdrantKeywordIndex) -> None:
    other = QdrantKeywordIndex(index._client, "atlas_test")  # another server, same database
    await index.delete_document("csv")
    assert all(e["metadata"]["doc_id"] != "csv"
               for e, _ in await other.search_async("csv file", 3))
    await index.set_document_acl("parquet", ["group:x"])
    assert await other.search_async("parquet", 3, frozenset({"public"})) == []


async def test_prune_drops_the_tail_of_a_shorter_document() -> None:
    kw = QdrantKeywordIndex(AsyncQdrantClient(location=":memory:"), "atlas_p")
    await kw.upsert([_chunk("csv", doc="d", index=i) for i in range(3)])
    await kw.prune_document("d", 1)
    await kw.refresh()
    assert kw.chunk_count() == 1


async def test_the_listing_feeds_sources_and_access_tokens(index: QdrantKeywordIndex) -> None:
    await index.upsert([_chunk("trigger", acl=["group:hr"])])
    await index.refresh()
    assert index.chunk_count() == 3
    assert {r["source"] for r in index.sources(frozenset({"public"}))} == {"csv.md", "parquet.md"}
    assert index.acl_tokens() == {"public", "group:hr"}


async def test_a_sheet_with_nothing_indexed_searches_empty() -> None:
    kw = QdrantKeywordIndex(AsyncQdrantClient(location=":memory:"), "atlas_empty")
    assert await kw.search_async("anything", 5) == []
    await kw.refresh()
    assert kw.chunk_count() == 0


def test_the_keyword_collection_is_never_listed_as_a_sheet() -> None:
    assert collection_to_namespace(keyword_collection("atlas_duckdb")) is None
    assert collection_to_namespace("atlas_duckdb") == "duckdb"
