#!/usr/bin/env python3
"""
trace_request.py — what happened to one question, read from the live logs (E5.4).

    python scripts/trace_request.py 1a2b3c4d        # one request, by its ref
    python scripts/trace_request.py --recent 20     # the last questions, slowest step each

The ref is the request id: Admin → Questions → Activity shows its first 8 characters,
an error message quotes it whole, and every response carries it in the
X-Request-ID header. Reads Cloud Logging with gcloud; free. Question text is
withheld from the logs (E4.2), so nothing here prints what anyone asked.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from typing import Any

PROJECT = "atlas-rag-rush"
SERVICE = "atlas-api"
_REF = re.compile(r"^[0-9a-f-]{8,36}$")
# What a timeline line shows, in this order, when the entry has it.
SHOWN = ("status_code", "duration_ms", "classification", "chunks", "refused", "faithful",
         "failed", "stage", "total_ms", "cost_usd", "error_type", "error")


def _filter(extra: str) -> str:
    return (f'resource.type="cloud_run_revision" AND '
            f'resource.labels.service_name="{SERVICE}" AND {extra}')


def _read(extra: str, limit: int, freshness: str = "30d") -> list[dict[str, Any]]:
    out = subprocess.run(
        ["gcloud", "logging", "read", _filter(extra), "--project", PROJECT,
         "--limit", str(limit), "--freshness", freshness, "--format", "json"],
        capture_output=True, text=True, check=True).stdout
    return list(json.loads(out or "[]"))


def slowest(stage_ms: dict[str, float] | None) -> str:
    """The step a request spent most of its time in, as `name 1234 ms`."""
    if not stage_ms:
        return "-"
    name, ms = max(stage_ms.items(), key=lambda kv: kv[1])
    return f"{name} {ms:.0f} ms"


def timeline_line(entry: dict[str, Any]) -> str:
    """One log entry as a single readable line."""
    p = entry.get("jsonPayload") or {}
    t = str(entry.get("timestamp", ""))[11:23]
    sev = str(entry.get("severity") or p.get("level") or "").upper()[:5]
    event = p.get("event") or (entry.get("textPayload") or "")[:80]
    parts = [f"{k}={p[k]}" for k in SHOWN if p.get(k) is not None]
    if p.get("stage_ms"):
        parts.append("steps: " + ", ".join(f"{k} {v:.0f}" for k, v in p["stage_ms"].items()))
    return f"{t}  {sev:<5} {event}  " + "  ".join(parts)


def recent_line(entry: dict[str, Any]) -> str:
    p = entry.get("jsonPayload") or {}
    t = str(entry.get("timestamp", ""))[:16].replace("T", " ")
    ref = str(p.get("request_id", ""))[:8]
    flags = [w for w, on in (("FAILED", p.get("failed")), ("refused", p.get("refused")),
                             ("unfaithful", p.get("faithful") is False)) if on]
    total = p.get("total_ms")
    total_s = f"{total / 1000:5.1f} s" if isinstance(total, (int, float)) else "    -  "
    return f"{t}  ref {ref}  {total_s}  slowest: {slowest(p.get('stage_ms')):<22} {' '.join(flags)}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("ref", nargs="?")
    parser.add_argument("--recent", type=int, metavar="N")
    args = parser.parse_args()
    if args.recent:
        rows = _read('jsonPayload.event="query_complete"', args.recent, "7d")
        for e in reversed(rows):
            print(recent_line(e))
        return 0
    if not args.ref or not _REF.match(args.ref.lower()):
        parser.error("give a ref (8+ characters of a request id) or --recent N")
    rows = _read(f'jsonPayload.request_id:"{args.ref.lower()}"', 200)
    if not rows:
        print(f"No log lines for {args.ref} in the last 30 days.", file=sys.stderr)
        return 1
    ids = {str((e.get("jsonPayload") or {}).get("request_id")) for e in rows}
    if len(ids) > 1:
        print(f"{args.ref} matches {len(ids)} requests; give more characters.", file=sys.stderr)
        return 1
    print(f"Request {ids.pop()}")
    for e in sorted(rows, key=lambda e: str(e.get("timestamp", ""))):
        print(timeline_line(e))
    return 0


if __name__ == "__main__":
    sys.exit(main())
