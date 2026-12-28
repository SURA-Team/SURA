"""Propriedades por tipo (SPEC-011, T035; cenario 3.1 e DEC-067 q1)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from contract_schema import assert_matches_response
from property_contract_support import (
    TYPE_SECTORS_TOKEN,
    ContractContext,
    contract_context,
)
from property_sector_contract_support import OTHER_DOCUMENT


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def test_3_1_ContaAtivasEInativasSemOServicoDeUsuarios(api) -> None:
    api.create()
    inactive = api.create(name="Hotel Litoral", document=OTHER_DOCUMENT)["id"]
    response = api.client.post(f"/api/v1/properties/{inactive}/inactivate", headers=api.headers())
    assert response.status_code == 200, response.text
    api.counter.available = False
    api.managers.available = False

    hotel = api.client.get(
        "/api/v1/property-types/hotel/sectors", headers=api.headers(TYPE_SECTORS_TOKEN)
    )
    headquarters = api.client.get(
        "/api/v1/property-types/headquarters/sectors", headers=api.headers(TYPE_SECTORS_TOKEN)
    )

    assert hotel.json()["data"]["propertiesCount"] == 2
    assert headquarters.json()["data"]["propertiesCount"] == 0
    assert_matches_response(hotel.json(), "getPropertyTypeSectors", 200)
