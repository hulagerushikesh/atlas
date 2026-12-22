#!/usr/bin/env python3
"""
stub_model.py — a stand-in model provider for testing the quickstart for free.

The quickstart's CI job needs a model to answer, and a real one costs money
and a secret on every push. This serves the two OpenAI-compatible endpoints
Atlas calls, with no network and no key:

    POST /v1/embeddings         a hashed bag of words, so passages sharing
                                words with the question still rank first
    POST /v1/chat/completions   JSON-mode calls (router, grader, checker,
                                suggestions) get one reply that satisfies them
                                all; the answer call quotes passage [1] and
                                cites it

Its answers prove the plumbing — compose, corpus fetch, ingest, retrieval,
the cited-answer path — and nothing about answer quality. Standard library
only, so CI runs it without installing anything.

    python3 scripts/stub_model.py --port 9999
    OPENAI_BASE_URL=http://host.docker.internal:9999/v1
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

_WORD = re.compile(r"[a-z0-9_]+")
_PASSAGE_ONE = re.compile(r"\[1\] Source: [^\n]*\n(.+?)(?:\n\n---\n\n|\Z)", re.S)

# One reply for every JSON-mode prompt: each caller reads only its own keys.
_JSON_REPLY = {
    "classification": "simple",
    "reasoning": "stub model",
    "sufficient": True,
    "score": 0.9,
    "claims": [{"claim": "stub", "verdict": "supported", "evidence": "stub"}],
    "faithfulness_score": 1.0,
    "summary": "stub model",
    "sub_queries": [],
    "questions": ["What does this document cover?"],
}


def embed(text: str, dims: int) -> list[float]:
    """Hashed bag of words, unit length. Same words, same direction."""
    # Sparse first, rounded on the way out: an ingest sends ~40 batches of
    # 100 at once, and full-precision dense lists made the replies slow
    # enough for the client to time out.
    counts: dict[int, float] = {}
    for word in _WORD.findall(text.lower()):
        h = int.from_bytes(hashlib.blake2b(word.encode(), digest_size=8).digest(), "big")
        counts[h % dims] = counts.get(h % dims, 0.0) + (1.0 if (h >> 32) & 1 else -1.0)
    norm = math.sqrt(sum(v * v for v in counts.values())) or 1.0
    vec = [0.0] * dims
    for i, v in counts.items():
        vec[i] = round(v / norm, 5)
    return vec


def answer(messages: list[dict[str, Any]], json_mode: bool) -> str:
    if json_mode:
        return json.dumps(_JSON_REPLY)
    user = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
    match = _PASSAGE_ONE.search(str(user))
    if not match:
        return "A stub reply."
    # The first sentence of passage [1], flattened, with its citation.
    text = " ".join(match.group(1).split())
    sentence = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0][:240].rstrip(" .")
    return f"{sentence} [1]."


def _usage(prompt: str, reply: str) -> dict[str, int]:
    p, c = len(prompt) // 4 + 1, len(reply) // 4 + 1
    return {"prompt_tokens": p, "completion_tokens": c, "total_tokens": p + c}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:  # quiet
        pass

    def _send(self, body: dict[str, Any]) -> None:
        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        self._send({"status": "ok"})

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path.endswith("/embeddings"):
            inputs = body.get("input", [])
            inputs = [inputs] if isinstance(inputs, str) else inputs
            dims = int(body.get("dimensions") or 1536)
            self._send({
                "object": "list", "model": body.get("model", "stub"),
                "data": [{"object": "embedding", "index": i, "embedding": embed(t, dims)}
                         for i, t in enumerate(inputs)],
                "usage": {"prompt_tokens": sum(len(t) // 4 + 1 for t in inputs),
                          "total_tokens": sum(len(t) // 4 + 1 for t in inputs)},
            })
            return
        if self.path.endswith("/chat/completions"):
            messages = body.get("messages", [])
            json_mode = (body.get("response_format") or {}).get("type") == "json_object"
            reply = answer(messages, json_mode)
            usage = _usage(json.dumps(messages), reply)
            base = {"id": "stub", "created": int(time.time()), "model": body.get("model", "stub")}
            if body.get("stream"):
                self._stream(base, reply, usage)
            else:
                self._send({**base, "object": "chat.completion", "usage": usage, "choices": [
                    {"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": reply}}]})
            return
        self.send_error(404)

    def _stream(self, base: dict[str, Any], reply: str, usage: dict[str, int]) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        chunks = [{"index": 0, "delta": {"role": "assistant", "content": w}, "finish_reason": None}
                  for w in re.findall(r"\S+\s*", reply)]
        events = [{**base, "object": "chat.completion.chunk", "choices": [c]} for c in chunks]
        events.append({**base, "object": "chat.completion.chunk", "usage": usage, "choices": [
            {"index": 0, "delta": {}, "finish_reason": "stop"}]})
        for event in events:
            self.wfile.write(f"data: {json.dumps(event)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9999)
    args = parser.parse_args()
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
