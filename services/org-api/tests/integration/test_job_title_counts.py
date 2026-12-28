"""Numeros de cargos na lista e no detalhe (SPEC-011, T009; cenarios 1.1, 1.2, 1.4 a 1.6).

A API roda inteira, com o cliente de verdade e o Servico de Usuarios em duble HTTP.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from job_title_counts_support import job_title_counts_context


@pytest.fixture
def api() -> Iterator:
    yield from job_title_counts_context()


def _catalog(api) -> list[str]:
    ids = [api.create(name) for name in ("Camareira", "Gerente", "Recepcionista")]
    api.inactivate(ids[1])
    api.users.counts = {ids[0]: (5, 2), ids[1]: (0, 0), ids[2]: (3, 1)}
    return ids


def test_1_1_IndicadoresBatemComOsCadastros(api) -> None:
    _catalog(api)

    data = api.listing(status="all")["data"]

    assert data["indicators"] == {
        "activeCount": 2,
        "inactiveCount": 1,
        "totalCount": 3,
        "collaboratorsCount": 8,
    }


def test_1_2_IndicadoresAcompanhamBuscaESituacao(api) -> None:
    _catalog(api)

    assert api.listing(status="active")["data"]["indicators"]["inactiveCount"] == 0
    assert api.listing(status="all", search="cama")["data"]["indicators"] == {
        "activeCount": 1,
        "inactiveCount": 0,
        "totalCount": 1,
        "collaboratorsCount": 5,
    }


def test_1_2_IndicadoresContamTodasAsPaginasEmLotes(api) -> None:
    ids = [api.create(f"Cargo {index:03}") for index in range(105)]
    api.users.counts = {job_title_id: (1, 1) for job_title_id in ids}
    api.users.requests.clear()

    data = api.listing(pageSize=20)["data"]

    assert len(data["items"]) == 20
    assert data["indicators"]["totalCount"] == 105
    assert data["indicators"]["collaboratorsCount"] == 105
    assert len(api.users.requests) == 2


def test_1_4_DetalheContaColaboradoresEPropriedades(api) -> None:
    ids = _catalog(api)

    data = api.detail(ids[0])["data"]

    assert (data["collaboratorsCount"], data["propertiesCount"]) == (5, 2)


def test_1_5_PreviaTrazTresPessoasPropriedadeETotal(api) -> None:
    ids = _catalog(api)
    api.users.users[ids[0]] = [
        (f"u-{index}", f"Pessoa {index}", "property-1" if index else "property-x")
        for index in range(5)
    ]

    linked = api.detail(ids[0])["data"]["linkedUsers"]

    assert linked["totalCount"] == 5
    assert linked["items"] == [
        {"id": "u-0", "name": "Pessoa 0"},
        {"id": "u-1", "name": "Pessoa 1", "propertyName": "Hotel Curitiba Centro"},
        {"id": "u-2", "name": "Pessoa 2", "propertyName": "Hotel Curitiba Centro"},
    ]


def test_1_6_ComEscopoOmiteOsNumerosSomados(api) -> None:
    ids = _catalog(api)
    api.users.users[ids[0]] = [("u-1", "Ana", "property-1")]
    api.users.mode = "scoped"

    listing = api.listing()["data"]
    data = api.detail(ids[0])["data"]

    assert "collaboratorsCount" not in listing["indicators"]
    assert all("collaboratorsCount" not in item for item in listing["items"])
    assert "collaboratorsCount" not in data and "propertiesCount" not in data
    assert "totalCount" not in data["linkedUsers"]
    assert len(data["linkedUsers"]["items"]) == 1


def test_1_6_SemLeituraDeUsuariosASecaoSome(api) -> None:
    ids = _catalog(api)
    api.users.cannot_read_users = True

    data = api.detail(ids[0])["data"]

    assert "linkedUsers" not in data
    assert data["collaboratorsCount"] == 5


def test_UsuariosForaDeixaNuloENuncaZero(api) -> None:
    ids = _catalog(api)
    api.users.mode = "down"

    listing = api.listing(status="all")["data"]
    data = api.detail(ids[0])["data"]

    assert listing["indicators"]["collaboratorsCount"] is None
    assert listing["indicators"]["totalCount"] == 3
    assert all(item["collaboratorsCount"] is None for item in listing["items"])
    assert data["collaboratorsCount"] is None
    assert data["propertiesCount"] is None
    assert data["linkedUsers"] is None
