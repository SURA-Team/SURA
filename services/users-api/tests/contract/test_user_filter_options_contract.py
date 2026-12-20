"""Contrato de `getUserFilterOptions` (SPEC-019, T032; casos F1 a F7)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from structure_options_support import OptionsApi, assert_matches, options_api, shape

PATH = "/filter-options"
ALL_SECTORS = {
    "s-governanca": ["c-camareira"],
    "s-recepcao": ["c-gerente-recepcao", "c-recepcionista"],
}


@pytest.fixture
def api() -> Iterator[OptionsApi]:
    yield from options_api()


def _data(response) -> dict:
    assert response.status_code == 200, response.text
    body = response.json()
    assert_matches(body, "StructureOptionsEnvelope")
    return body["data"]


def test_F1_SemEscopoTodasAsAtivasENadaTravado(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "ana"))

    assert data["fixed"] == {"propertyId": None, "sectorId": None}
    assert shape(data) == {
        "p-batel": ALL_SECTORS,
        "p-centro": ALL_SECTORS,
        "p-sede": {"s-financeiro": ["c-analista", "c-diretor"]},
    }
    assert [prop["name"] for prop in data["properties"]] == ["Hotel Batel", "Hotel Centro", "Sede"]
    assert api.structure.calls == ["corr-1"]


def test_F2_EscopoPropertySoAPropriedadeComTodosOsCargos(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "bruno"))

    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": None}
    assert shape(data) == {"p-batel": ALL_SECTORS}


def test_F3_EscopoSectorTravaPropriedadeESetor(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "carla"))

    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": "s-recepcao"}
    assert shape(data) == {"p-batel": {"s-recepcao": ["c-gerente-recepcao", "c-recepcionista"]}}


@pytest.mark.parametrize("token", ["sem-permissao", "davi"])
def test_F4_F5_SemPermissaoOuEscopoSemVinculoRetorna403(api: OptionsApi, token: str) -> None:
    response = api.get(PATH, token)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert api.structure.calls == []


def test_F6_EstruturaForaDoArRetorna503SemOpcoes(api: OptionsApi) -> None:
    api.structure.unavailable = True

    response = api.get(PATH, "ana")

    assert response.status_code == 503
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "data" not in body


@pytest.mark.parametrize("query", ["?propertyId=p-batel", "?status=active", "?page=1"])
def test_F7_ParametroDesconhecidoRetorna400(api: OptionsApi, query: str) -> None:
    response = api.get(f"{PATH}{query}", "ana")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_SemTokenRetorna401(api: OptionsApi) -> None:
    response = api.client.get("/api/v1/users/filter-options")

    assert response.status_code == 401
