"""Avatares do card da propriedade (SPEC-011, T029; cenarios 5.2 e 5.3)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import ContractContext, contract_context
from property_sector_contract_support import OTHER_DOCUMENT

from org_api.application.ports.collaborator_aggregates import (
    AggregateOutOfReachError,
    UserPreview,
)


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def _cards(api: ContractContext) -> list[dict]:
    response = api.client.get("/api/v1/properties", headers=api.headers())
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def test_5_2_PropriedadeSemColaboradorNaoTemPreviaNemConsulta(api) -> None:
    api.create()

    [card] = _cards(api)

    assert card["collaboratorsCount"] == 0
    assert "collaboratorPreviews" not in card
    assert api.aggregates.calls == []


def test_5_3_SemUsersReadFicaSoONumero(api) -> None:
    property_id = api.create()["id"]
    api.counter.counts = {property_id: 4}
    api.aggregates.failure = AggregateOutOfReachError

    [card] = _cards(api)

    assert card["collaboratorsCount"] == 4
    assert "collaboratorPreviews" not in card


def test_UmaSoConsultaDePreviasPorPagina(api) -> None:
    first = api.create()["id"]
    second = api.create(name="Hotel Litoral", document=OTHER_DOCUMENT)["id"]
    api.counter.counts = {first: 1, second: 2}
    api.aggregates.previews = {first: (UserPreview("u-1", "Ana"),)}

    cards = {card["id"]: card for card in _cards(api)}

    assert cards[first]["collaboratorPreviews"] == [{"id": "u-1", "name": "Ana"}]
    assert "collaboratorPreviews" not in cards[second]
    assert [kind for kind, _, _ in api.aggregates.calls] == ["properties"]
