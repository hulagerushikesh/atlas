"""
scripts/stub_model.py: the free stand-in model the quickstart's CI job uses.

If it stops satisfying Atlas's callers, the CI job fails for the stub's
reason, not the quickstart's; these pin what each caller needs from it.
"""

from __future__ import annotations

import importlib.util
import json
import math
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from atlas.orchestration.generator import _CITATION_RE

_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "stub_model.py"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("stub_model", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["stub_model"] = module
    spec.loader.exec_module(module)
    return module


stub = _load()


def _cos(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


class TestEmbed:
    def test_unit_length_and_requested_size(self) -> None:
        vec = stub.embed("CREATE TRIGGER exists in DuckDB 2.0", 64)
        assert len(vec) == 64
        assert math.isclose(sum(v * v for v in vec), 1.0, abs_tol=1e-4)  # rounded to 5 places

    def test_shared_words_rank_above_unrelated(self) -> None:
        q = stub.embed("what type is the literal X'CAFE'", 1536)
        near = stub.embed("The literal X'CAFE' is a BLOB type.", 1536)
        far = stub.embed("Install the Python client with pip.", 1536)
        assert _cos(q, near) > _cos(q, far)


class TestAnswer:
    def test_json_mode_satisfies_every_caller(self) -> None:
        parsed = json.loads(stub.answer([], json_mode=True))
        for key in ("classification", "score", "sufficient", "claims",
                    "faithfulness_score", "sub_queries", "questions"):
            assert key in parsed
        assert parsed["classification"] == "simple"

    def test_answer_quotes_passage_one_with_a_citation(self) -> None:
        user = ("Context:\n[1] Source: sql/blob.md\nX'CAFE' is a BLOB.\nMore text.\n\n---\n\n"
                "[2] Source: other.md\nUnrelated.\n\nQuestion: what type?")
        reply = stub.answer([{"role": "user", "content": user}], json_mode=False)
        assert reply.startswith("X'CAFE' is a BLOB")
        assert _CITATION_RE.findall(reply) == ["1"]


@pytest.fixture()
def server() -> Any:
    srv = ThreadingHTTPServer(("127.0.0.1", 0), stub.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url: str, body: dict[str, Any]) -> bytes:
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return bytes(resp.read())


class TestOverHTTP:
    """Through the real OpenAI client, the way Atlas calls it."""

    def test_embeddings_and_chat(self, server: str) -> None:
        from openai import OpenAI

        client = OpenAI(api_key="stub", base_url=f"{server}/v1", max_retries=0)
        emb = client.embeddings.create(model="m", input=["a b", "c"], dimensions=8)
        assert [len(d.embedding) for d in emb.data] == [8, 8]
        chat = client.chat.completions.create(
            model="m", messages=[{"role": "user", "content": "hi"}],
            response_format={"type": "json_object"})
        assert json.loads(chat.choices[0].message.content or "")["sufficient"] is True

    def test_stream_ends_with_done(self, server: str) -> None:
        raw = _post(f"{server}/v1/chat/completions", {
            "stream": True,
            "messages": [{"role": "user", "content": "[1] Source: a\nHello there.\n\nQuestion: q"}],
        }).decode()
        events = [line[6:] for line in raw.splitlines() if line.startswith("data: ")]
        assert events[-1] == "[DONE]"
        text = "".join(json.loads(e)["choices"][0]["delta"].get("content", "") for e in events[:-1])
        assert text == "Hello there [1]."
