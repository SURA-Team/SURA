"""Contrato de `getInvitationOptions` (SPEC-019, T024; casos I1 a I6)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from structure_options_support import OptionsApi, assert_matches, options_api, shape

PATH = "/invitation-options"


@pytest.fixture
def api() -> Iterator[OptionsApi]:
    yield from options_api()


def _data(response) -> dict:
    assert response.status_code == 200, response.text
    body = response.json()
    assert_matches(body, "StructureOptionsEnvelope")
    return body["data"]


def test_I1_EscopoPropertyComCargosInferiores(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "bruno"))

    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": None}
    assert shape(data) == {
        "p-batel": {
            "s-governanca": ["c-camareira"],
            "s-recepcao": ["c-gerente-recepcao", "c-recepcionista"],
        }
    }


def test_I2_EscopoSectorSoORecepcionista(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "carla"))

    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": "s-recepcao"}
    assert shape(data) == {"p-batel": {"s-recepcao": ["c-recepcionista"]}}


def test_I3_SemEscopoTodasAsAtivasETodosOsCargos(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "ana"))

    assert data["fixed"] == {"propertyId": None, "sectorId": None}
    assert set(shape(data)) == {"p-batel", "p-centro", "p-sede"}
    assert shape(data)["p-centro"]["s-recepcao"] == ["c-gerente-recepcao", "c-recepcionista"]
    assert shape(data)["p-sede"] == {"s-financeiro": ["c-analista", "c-diretor"]}


@pytest.mark.parametrize("token", ["sem-permissao", "davi"])
def test_I4_SemPermissaoOuEscopoSemVinculoRetorna403(api: OptionsApi, token: str) -> None:
    response = api.get(PATH, token)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_I5_SetorSemCargoNoAlcanceFicaComListaVazia(api: OptionsApi) -> None:
    data = _data(api.get(PATH, "carla-recep"))

    assert shape(data) == {"p-batel": {"s-recepcao": []}}


def test_I6_EstruturaForaDoArRetorna503(api: OptionsApi) -> None:
    api.structure.unavailable = True

    response = api.get(PATH, "bruno")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "data" not in response.json()


def test_ParametroDesconhecidoRetorna400(api: OptionsApi) -> None:
    response = api.get(f"{PATH}?propertyId=p-batel", "bruno")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
