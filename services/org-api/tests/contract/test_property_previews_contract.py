"""`collaboratorPreviews` so em `listProperties` (SPEC-011, T029; cenario 5.1)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from contract_schema import assert_matches_response
from property_contract_support import ContractContext, contract_context

from org_api.application.ports.collaborator_aggregates import UserPreview


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def test_5_1_ListaTrazAteTresPreviasEODetalheNao(api) -> None:
    property_id = api.create()["id"]
    api.counter.counts = {property_id: 8}
    api.aggregates.previews = {
        property_id: tuple(UserPreview(f"u-{n}", f"Pessoa {n}") for n in range(3))
    }

    listing = api.client.get("/api/v1/properties", headers=api.headers())
    detail = api.client.get(f"/api/v1/properties/{property_id}", headers=api.headers())

    assert_matches_response(listing.json(), "listProperties", 200)
    assert len(listing.json()["data"]["items"][0]["collaboratorPreviews"]) == 3
    assert "collaboratorPreviews" not in detail.json()["data"]
