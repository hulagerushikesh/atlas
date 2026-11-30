"""
Back up what Atlas cannot rebuild, and prove it can be put back (E5.4).

Atlas keeps state in two places:

  * Qdrant: every passage, its embedding and its access list, one collection
    per sheet. Re-embedding costs money and needs the original files, which
    Atlas does not keep, so this is the copy that matters.
  * Firestore: organisations, members, sheets, keys, Drive links, spending,
    the audit record. Firestore's own daily backup covers it (set up by
    scripts/setup_backup_gcp.sh); this module only restores one and counts.

Usage:
    python -m atlas.backup dump  --bucket B     # daily, as a Cloud Run job
    python -m atlas.backup drill --bucket B     # restore, check, time, clean up
    (--local DIR in place of --bucket for a folder on disk)

A dump is a folder named by its UTC time:
    <stamp>/qdrant/<collection>.json        vector size, distance, indexes
    <stamp>/qdrant/<collection>.jsonl.gz    one point per line
    <stamp>/manifest.json                   written last: a dump without it
                                            is unfinished and never restored

Vectors are stored as base64 float32, so they round-trip exactly and the
file is a third the size of JSON numbers.

The drill restores each collection under a "drill__" name, which the app
never lists as a sheet (sheets are "atlas_*"), checks it against the dump,
and deletes it whatever happened. It writes to whichever Qdrant QDRANT_URL
names, but only to drill__ collections, and refuses one that already exists.
"""

from __future__ import annotations

import argparse
import base64
import gzip
import io
import json
import struct
import sys
import time
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol, cast

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PayloadSchemaType, PointStruct, VectorParams

DRILL_PREFIX = "drill__"
_SCROLL = 256
_UPSERT = 100
_SAMPLE = 25


class BackupError(RuntimeError):
    pass


# ── where dumps live ──────────────────────────────────────────────────────────


class Store(Protocol):
    def put(self, path: str, data: bytes) -> None: ...
    def get(self, path: str) -> bytes: ...
    def manifests(self) -> list[str]: ...


class LocalStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def put(self, path: str, data: bytes) -> None:
        target = self._root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def get(self, path: str) -> bytes:
        return (self._root / path).read_bytes()

    def manifests(self) -> list[str]:
        return [str(p.relative_to(self._root)) for p in self._root.glob("*/manifest.json")]


class GcsStore:
    def __init__(self, bucket: str) -> None:
        from google.cloud import storage  # type: ignore[attr-defined]  # job and drill only

        self._bucket = storage.Client().bucket(bucket)

    def put(self, path: str, data: bytes) -> None:
        self._bucket.blob(path).upload_from_string(data, timeout=600)

    def get(self, path: str) -> bytes:
        data: bytes = self._bucket.blob(path).download_as_bytes(timeout=600)
        return data

    def manifests(self) -> list[str]:
        return [b.name for b in self._bucket.list_blobs(match_glob="*/manifest.json")]


def latest_manifest(store: Store) -> tuple[str, dict[str, Any]] | None:
    """The newest finished dump: (stamp, manifest), or None if there is none."""
    names = sorted(store.manifests())
    if not names:
        return None
    stamp = names[-1].split("/", 1)[0]
    return stamp, json.loads(store.get(names[-1]))


# ── Qdrant ────────────────────────────────────────────────────────────────────


def _pack(vector: Any) -> str:
    if not isinstance(vector, list):
        raise BackupError("only collections with one unnamed vector are supported")
    return base64.b64encode(struct.pack(f"<{len(vector)}f", *vector)).decode()


def _unpack(packed: str) -> list[float]:
    raw = base64.b64decode(packed)
    return list(struct.unpack(f"<{len(raw) // 4}f", raw))


def dump_collection(client: QdrantClient, name: str) -> tuple[dict[str, Any], bytes]:
    info = client.get_collection(name)
    params = info.config.params.vectors
    if not isinstance(params, VectorParams):
        raise BackupError(f"{name}: named vectors are not supported")
    buf = io.BytesIO()
    count = 0
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        offset = None
        while True:
            points, offset = client.scroll(
                name, limit=_SCROLL, offset=offset, with_payload=True, with_vectors=True
            )
            for p in points:
                row = {"id": p.id, "vector": _pack(p.vector), "payload": p.payload}
                gz.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")).encode())
                gz.write(b"\n")
                count += 1
            if offset is None:
                break
    meta = {
        "collection": name,
        "points": count,
        "size": params.size,
        "distance": params.distance.value,
        "payload_indexes": {
            field: index.data_type.value
            for field, index in sorted((info.payload_schema or {}).items())
        },
    }
    return meta, buf.getvalue()


def _rows(blob: bytes) -> Iterator[dict[str, Any]]:
    for line in gzip.decompress(blob).splitlines():
        if line:
            yield json.loads(line)


def restore_collection(
    client: QdrantClient, meta: dict[str, Any], blob: bytes, target: str
) -> int:
    """Write the dump into a new collection *target*. Never overwrites."""
    if client.collection_exists(target):
        raise BackupError(f"{target} already exists; refusing to overwrite it")
    client.create_collection(
        target,
        vectors_config=VectorParams(size=meta["size"], distance=Distance(meta["distance"])),
    )
    for field, kind in meta["payload_indexes"].items():
        client.create_payload_index(target, field, field_schema=PayloadSchemaType(kind))
    batch: list[PointStruct] = []
    written = 0
    for row in _rows(blob):
        batch.append(PointStruct(id=row["id"], vector=_unpack(row["vector"]),
                                 payload=row["payload"]))
        if len(batch) == _UPSERT:
            client.upsert(target, batch, wait=True)
            written += len(batch)
            batch = []
    if batch:
        client.upsert(target, batch, wait=True)
        written += len(batch)
    return written


def verify_restored(
    client: QdrantClient, meta: dict[str, Any], blob: bytes, target: str
) -> list[str]:
    """What differs between *target* and the dump; empty when it matches.

    Every point is counted; a spread sample is compared field by field and
    searched for, so a passage that came back but cannot be found shows up.
    """
    problems: list[str] = []
    name = meta["collection"]
    got = client.count(target, exact=True).count
    if got != meta["points"]:
        problems.append(f"{name}: {got} passages restored, dump has {meta['points']}")
    rows = list(_rows(blob))
    sample = rows[:: max(1, len(rows) // _SAMPLE)][:_SAMPLE]
    if not sample:
        return problems
    stored = {
        str(p.id): p
        for p in client.retrieve(target, ids=[r["id"] for r in sample],
                                 with_payload=True, with_vectors=True)
    }
    for row in sample:
        point = stored.get(str(row["id"]))
        if point is None:
            problems.append(f"{name}: passage {row['id']} missing")
            continue
        if point.payload != row["payload"]:
            problems.append(f"{name}: passage {row['id']} text or access list differs")
        want = _unpack(row["vector"])
        have = cast(list[float], point.vector if isinstance(point.vector, list) else [])
        if len(have) != len(want) or max(
            abs(a - b) for a, b in zip(have, want, strict=True)
        ) > 1e-5:
            problems.append(f"{name}: passage {row['id']} embedding differs")
    probe = sample[0]
    hits = client.query_points(target, query=_unpack(probe["vector"]), limit=1).points
    if not hits or hits[0].score < 0.9999:
        problems.append(f"{name}: searching for a restored passage does not find it")
    indexes = set((client.get_collection(target).payload_schema or {}).keys())
    missing = set(meta["payload_indexes"]) - indexes
    if missing:
        problems.append(f"{name}: search indexes missing: {', '.join(sorted(missing))}")
    return problems


def run_dump(client: QdrantClient, store: Store, now: datetime | None = None) -> dict[str, Any]:
    stamp = (now or datetime.now(UTC)).strftime("%Y-%m-%dT%H%MZ")
    started = time.monotonic()
    collections: dict[str, int] = {}
    for c in sorted(client.get_collections().collections, key=lambda c: c.name):
        if c.name.startswith(DRILL_PREFIX):
            continue  # a drill left behind by a crash is not data
        if c.name.endswith("__kw"):
            # E5.1's keyword collection holds the same passages as its sheet
            # and is rebuilt from it (scripts/build_keyword_index.py).
            continue
        meta, blob = dump_collection(client, c.name)
        store.put(f"{stamp}/qdrant/{c.name}.jsonl.gz", blob)
        store.put(f"{stamp}/qdrant/{c.name}.json", json.dumps(meta, indent=1).encode())
        collections[c.name] = meta["points"]
    manifest = {
        "stamp": stamp,
        "collections": collections,
        "seconds": round(time.monotonic() - started, 1),
    }
    store.put(f"{stamp}/manifest.json", json.dumps(manifest, indent=1).encode())
    return manifest


def drill_qdrant(client: QdrantClient, store: Store) -> dict[str, Any]:
    found = latest_manifest(store)
    if found is None:
        return {"problems": ["no finished backup to restore"], "collections": {}}
    stamp, manifest = found
    problems: list[str] = []
    timings: dict[str, float] = {}
    started = time.monotonic()
    for name, _count in sorted(manifest["collections"].items()):
        meta = json.loads(store.get(f"{stamp}/qdrant/{name}.json"))
        blob = store.get(f"{stamp}/qdrant/{name}.jsonl.gz")
        target = DRILL_PREFIX + name
        t0 = time.monotonic()
        try:
            restore_collection(client, meta, blob, target)
            problems += verify_restored(client, meta, blob, target)
        except Exception as exc:  # noqa: BLE001 -- report it, still clean up
            problems.append(f"{name}: restore failed: {exc}")
        finally:
            if client.collection_exists(target):
                client.delete_collection(target)
        timings[name] = round(time.monotonic() - t0, 1)
    return {
        "stamp": stamp,
        "collections": manifest["collections"],
        "seconds": timings,
        "total_seconds": round(time.monotonic() - started, 1),
        "problems": problems,
    }


# ── Firestore ─────────────────────────────────────────────────────────────────


# Cached answers (E5.2): rebuilt by asking again, changing by the minute, and
# not worth a read per document to count.
DISPOSABLE = frozenset({"atlas_answer_cache"})


def firestore_counts(db: Any) -> dict[str, int]:
    """Documents per collection path, ids replaced by * ("audit/*/audit_entries")."""
    counts: dict[str, int] = {}

    def walk(collections: Any, prefix: str) -> None:
        for col in collections:
            if col.id in DISPOSABLE:
                continue
            path = f"{prefix}{col.id}"
            n = 0
            for doc in col.list_documents():
                n += 1 if doc.get().exists else 0
                walk(doc.collections(), f"{path}/*/")
            if n:
                counts[path] = counts.get(path, 0) + n

    walk(db.collections(), "")
    return counts


def drill_firestore(
    project: str,
    admin: Any = None,
    client_for: Callable[[str], Any] | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Restore the newest daily backup into a scratch database, count, delete."""
    if admin is None:
        from google.cloud.firestore_admin_v1 import FirestoreAdminClient

        admin = FirestoreAdminClient()
    if client_for is None:
        from google.cloud import firestore

        def client_for(database: str) -> Any:
            return firestore.Client(project=project, database=database)

    live_db = f"projects/{project}/databases/(default)"
    backups = [
        b for b in admin.list_backups(parent=f"projects/{project}/locations/-").backups
        if b.database == live_db and b.state.name == "READY"
    ]
    if not backups:
        return {"problems": ["no Firestore backup yet (the first daily one may not have run)"]}
    newest = max(backups, key=lambda b: b.snapshot_time)
    scratch = "drill-" + (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M")
    problems: list[str] = []
    started = time.monotonic()
    restored: dict[str, int] = {}
    try:
        admin.restore_database(request={
            "parent": f"projects/{project}", "database_id": scratch, "backup": newest.name,
        }).result(timeout=3600)
        restore_seconds = round(time.monotonic() - started, 1)
        restored = firestore_counts(client_for(scratch))
    finally:
        try:
            admin.delete_database(name=f"projects/{project}/databases/{scratch}").result(
                timeout=600)
        except Exception as exc:  # noqa: BLE001 -- the caller must hear about it
            problems.append(f"scratch database {scratch} not deleted: {exc}")
    live = firestore_counts(client_for("(default)"))
    for path in sorted(live):
        if path not in restored:
            problems.append(f"Firestore {path}: in the live database, not in the backup")
    if not restored:
        problems.append("Firestore backup restored empty")
    return {
        "backup_taken": newest.snapshot_time.isoformat(),
        "restore_seconds": restore_seconds,
        "restored": restored,
        "live": live,
        "problems": problems,
    }


# ── command line ──────────────────────────────────────────────────────────────


def _qdrant_client() -> QdrantClient:
    from atlas.config import QdrantConfig

    cfg = QdrantConfig()
    key = cfg.api_key.get_secret_value() if cfg.api_key else None
    return QdrantClient(url=cfg.url, api_key=key, timeout=cfg.timeout_seconds)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m atlas.backup")
    parser.add_argument("command", choices=["dump", "drill"])
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--bucket")
    where.add_argument("--local", type=Path)
    parser.add_argument("--project", default="atlas-rag-rush")
    parser.add_argument("--skip-firestore", action="store_true")
    args = parser.parse_args(argv)

    store: Store = GcsStore(args.bucket) if args.bucket else LocalStore(args.local)
    client = _qdrant_client()
    if args.command == "dump":
        print(json.dumps(run_dump(client, store)))
        return 0

    report: dict[str, Any] = {"qdrant": drill_qdrant(client, store)}
    if not args.skip_firestore:
        report["firestore"] = drill_firestore(args.project)
    print(json.dumps(report, indent=1, default=str))
    return 1 if any(part["problems"] for part in report.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
