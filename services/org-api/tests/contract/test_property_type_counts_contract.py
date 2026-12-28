"""A troca dos setores do tipo nao devolve `propertiesCount` (SPEC-011, T036)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import (
    TYPE_SECTORS_TOKEN,
    ContractContext,
    contract_context,
)
from property_sector_contract_support import create_sector


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def test_TrocaNaoTrazAQuantidade(api) -> None:
    sector_id = create_sector(api)
    url = "/api/v1/property-types/hotel/sectors"
    headers = api.headers(TYPE_SECTORS_TOKEN)
    etag = api.client.get(url, headers=headers).headers["ETag"]

    response = api.client.put(
        url, json={"sectorIds": [sector_id]}, headers={**headers, "If-Match": etag}
    )

    assert response.status_code == 200, response.text
    assert "propertiesCount" not in response.json()["data"]
