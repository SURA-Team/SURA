"""Lista de propriedades sem o Servico de Usuarios (SPEC-011, T025; cenario 4.2)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from property_contract_support import ContractContext, contract_context


@pytest.fixture
def api() -> Iterator[ContractContext]:
    yield from contract_context()


def test_4_2_ColaboradoresNulosENuncaZeroSemAvatares(api) -> None:
    api.create()
    api.counter.available = False

    response = api.client.get("/api/v1/properties", headers=api.headers())

    assert response.status_code == 200
    [item] = response.json()["data"]["items"]
    assert item["collaboratorsCount"] is None
    assert "collaboratorPreviews" not in item
    assert api.aggregates.calls == []
