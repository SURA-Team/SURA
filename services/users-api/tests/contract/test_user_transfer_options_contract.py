"""Contrato de `getUserTransferOptions` (SPEC-019, T039; casos T1 a T11)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from structure_options_support import OptionsApi, assert_matches, options_api, shape


@pytest.fixture
def api() -> Iterator[OptionsApi]:
    yield from options_api()


def _path(user_id: str) -> str:
    return f"/{user_id}/transfer-options"


def _data(response) -> dict:
    assert response.status_code == 200, response.text
    body = response.json()
    assert_matches(body, "TransferOptionsEnvelope")
    return body["data"]


def _error(response, status: int) -> str:
    assert response.status_code == status, response.text
    return response.json()["error"]["code"]


def test_T1_EscopoPropertyComVinculoAtualECargosInferiores(api: OptionsApi) -> None:
    data = _data(api.get(_path("recep-batel"), "bruno"))

    assert data["currentLink"] == {
        "property": {"id": "p-batel", "name": "Hotel Batel"},
        "sector": {"id": "s-recepcao", "name": "Recepção"},
        "jobTitle": {"id": "c-recepcionista", "name": "Recepcionista"},
    }
    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": None}
    assert shape(data) == {
        "p-batel": {
            "s-governanca": ["c-camareira"],
            "s-recepcao": ["c-gerente-recepcao", "c-recepcionista"],
        }
    }
    assert api.names.calls == []


def test_T2_EscopoSectorTravaPropriedadeESetor(api: OptionsApi) -> None:
    data = _data(api.get(_path("recep-batel"), "carla"))

    assert data["fixed"] == {"propertyId": "p-batel", "sectorId": "s-recepcao"}
    assert shape(data) == {"p-batel": {"s-recepcao": ["c-recepcionista"]}}


def test_T3_AdminSemEscopoTodosOsDestinos(api: OptionsApi) -> None:
    data = _data(api.get(_path("camareira-centro"), "admin"))

    assert data["fixed"] == {"propertyId": None, "sectorId": None}
    assert set(shape(data)) == {"p-batel", "p-centro", "p-sede"}
    assert shape(data)["p-sede"] == {"s-financeiro": ["c-analista", "c-diretor"]}
    assert data["currentLink"]["jobTitle"] == {"id": "c-camareira", "name": "Camareira"}


def test_T3a_SemEscopoSemAdminRespeitaATravaDoCargo(api: OptionsApi) -> None:
    assert _error(api.get(_path("camareira-centro"), "ana"), 403) == "FORBIDDEN"
    assert api.structure.calls == []


def test_T4_SemPermissaoRetorna403(api: OptionsApi) -> None:
    assert _error(api.get(_path("recep-batel"), "sem-permissao"), 403) == "FORBIDDEN"


def test_EscopoSemVinculoRetorna403(api: OptionsApi) -> None:
    assert _error(api.get(_path("recep-batel"), "davi"), 403) == "FORBIDDEN"


def test_T5_OrigemForaDoAlcanceRetorna403(api: OptionsApi) -> None:
    assert _error(api.get(_path("recep-centro"), "bruno"), 403) == "FORBIDDEN"


def test_T6_MesmoCargoRetorna403(api: OptionsApi) -> None:
    assert _error(api.get(_path("gerente-hotel-2"), "bruno"), 403) == "FORBIDDEN"


def test_T7_UsuarioComAdminSoPorQuemTemOAdmin(api: OptionsApi) -> None:
    assert _error(api.get(_path("admin-colab"), "ana"), 403) == "FORBIDDEN"
    assert _data(api.get(_path("admin-colab"), "admin"))["currentLink"] is not None


@pytest.mark.parametrize(
    ("user_id", "code"),
    [("inativo", "USER_ALREADY_INACTIVE"), ("convidado", "USER_INVALID_STATE")],
)
def test_T8_SituacaoRetorna409(api: OptionsApi, user_id: str, code: str) -> None:
    assert _error(api.get(_path(user_id), "admin"), 409) == code


def test_T9_IdInexistente404SemEscopoE403ComEscopo(api: OptionsApi) -> None:
    assert _error(api.get(_path("nao-existe"), "ana"), 404) == "USER_NOT_FOUND"
    assert _error(api.get(_path("nao-existe"), "bruno"), 403) == "FORBIDDEN"


def test_T10_SemVinculoCurrentLinkNuloETodosOsDestinos(api: OptionsApi) -> None:
    data = _data(api.get(_path("admin-inicial"), "admin"))

    assert data["currentLink"] is None
    assert set(shape(data)) == {"p-batel", "p-centro", "p-sede"}


def test_VinculoComCargoInativadoUsaOsNomesDeGetUser(api: OptionsApi) -> None:
    data = _data(api.get(_path("analista-extinto"), "admin"))

    assert data["currentLink"]["jobTitle"] == {"id": "c-extinto", "name": "Cargo extinto"}
    assert api.names.calls == [("p-sede", "s-financeiro", "c-extinto")]


def test_T11_EstruturaForaDoArRetorna503(api: OptionsApi) -> None:
    api.structure.unavailable = True

    response = api.get(_path("recep-batel"), "bruno")

    assert _error(response, 503) == "SERVICE_UNAVAILABLE"
    assert "data" not in response.json()


def test_RespostaNaoTrazPerfis(api: OptionsApi) -> None:
    # FR-007: a transferencia nunca oferece atribuir nem remover o `admin`.
    data = _data(api.get(_path("recep-batel"), "admin"))

    assert "roles" not in data
    assert "admin" not in str(data)


def test_ParametroDesconhecidoRetorna400(api: OptionsApi) -> None:
    response = api.get(f"{_path('recep-batel')}?propertyId=p-batel", "bruno")

    assert _error(response, 400) == "VALIDATION_ERROR"
