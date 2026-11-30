"""E5.1 + E5.2: a server's first answer must be stored under the key every
later request uses, or the shared cache never finds it (seen live 2026-11-30)."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient


class _Listing:
    """A keyword index whose access tokens exist only after its listing is read."""

    stateless = True

    def __init__(self) -> None:
        self.listed = False

    def acl_tokens(self) -> frozenset[str]:
        return frozenset({"all"}) if self.listed else frozenset()

    def sources(self, *_: object) -> list[dict[str, object]]:
        return []

    def chunk_count(self) -> int:
        return 19


def test_the_first_answer_is_found_by_the_second_request(
        client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    from atlas.api.routes import query

    # A caller with access tokens, as every live caller has (the fixture has none).
    monkeypatch.setattr(query, "reader_access", lambda: frozenset({"all", "public"}))
    state = client.app.state.atlas  # type: ignore[attr-defined]
    listing = _Listing()
    state.registry.get.return_value.sparse_index = listing

    async def reconcile(*_: object, **__: object) -> None:
        listing.listed = True

    state.registry.reconcile_sparse = AsyncMock(side_effect=reconcile)
    first = client.post("/query", json={"query": "How do I read a CSV?", "stream": False})
    second = client.post("/query", json={"query": "How do I read a CSV?", "stream": False})
    assert first.status_code == second.status_code == 200
    assert first.json()["cached"] is False and second.json()["cached"] is True
