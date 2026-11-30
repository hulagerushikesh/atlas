#!/usr/bin/env python3
"""
build_keyword_index.py — fill each sheet's keyword collection from its passages (E5.1).

    python scripts/build_keyword_index.py            # every atlas_* sheet; free
    python scripts/build_keyword_index.py --sheet atlas_duckdb
    python scripts/build_keyword_index.py --rebuild  # drop and refill

Reads QDRANT_URL / QDRANT_API_KEY like the app. The keyword collection is
derived: every passage's text is already in its sheet's payload, so this
needs no model call and no original file, and it can be rerun at any time.
New writes keep it current by themselves once RETRIEVAL_KEYWORD_STORE=qdrant.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
import time

sys.path.insert(0, "src")

from qdrant_client import AsyncQdrantClient  # noqa: E402
from qdrant_client.models import PointStruct  # noqa: E402

from atlas.config import get_settings  # noqa: E402
from atlas.ingestion.keyword import (  # noqa: E402
    SUFFIX,
    VECTOR,
    QdrantKeywordIndex,
    passage_vector,
)

PAGE = 256


async def fill(client: AsyncQdrantClient, collection: str, rebuild: bool) -> tuple[int, int]:
    index = QdrantKeywordIndex(client, collection)
    if rebuild and await client.collection_exists(index.collection):
        await client.delete_collection(index.collection)
    await index.ensure()
    written, offset = 0, None
    while True:
        points, offset = await client.scroll(collection, limit=PAGE, offset=offset,
                                             with_payload=True, with_vectors=False)
        batch = [PointStruct(id=p.id, payload=p.payload or {},
                             vector={VECTOR: passage_vector((p.payload or {}).get("content", ""))})
                 for p in points]
        if batch:
            await client.upsert(index.collection, batch, wait=True)
            written += len(batch)
        if offset is None:
            break
    source = (await client.get_collection(collection)).points_count or 0
    target = (await client.get_collection(index.collection)).points_count or 0
    return source, target


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--sheet", help="one collection, e.g. atlas_duckdb")
    parser.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    q = get_settings().qdrant
    client = AsyncQdrantClient(url=q.url, api_key=q.api_key.get_secret_value() if q.api_key
                               else None, timeout=60)
    names = [c.name for c in (await client.get_collections()).collections]
    sheets = [args.sheet] if args.sheet else sorted(
        n for n in names if n.startswith("atlas_") and not n.endswith(SUFFIX))
    failed = 0
    for name in sheets:
        started = time.monotonic()
        source, target = await fill(client, name, args.rebuild)
        ok = source == target
        failed += not ok
        print(f"{name}: {source} passages → {target} keyword points "
              f"({time.monotonic() - started:.0f} s){'' if ok else '  MISMATCH'}")
    await client.close()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
