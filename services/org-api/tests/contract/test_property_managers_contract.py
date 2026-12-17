"""Contrato HTTP de `createProperty`, `getProperty` e `listProperties` com a lista de
responsaveis (SPEC-013, T019; ADR-040).

Cenarios 1.1 a 1.5, FR-011, a recusa do `managerId` antigo (research D1), a leitura sem o
nome com o Servico de Usuarios fora do ar e a regressao do FR-007.
"""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import (
    ContractContext,
    property_body,
)

from org_api.api.dependencies import get_property_manager_directory
from org_api.infrastructure.database.models import PropertyManagerModel
from org_api.main import app


def _managers(*user_ids: str, primary: str | None = None) -> list[dict[str, Any]]:
    chosen = primary or user_ids[0]
    return [{"id": user_id, "primary": user_id == chosen} for user_id in user_ids]


def _post(api: ContractContext, **overrides: Any):  # type: ignore[no-untyped-def]
    return api.client.post(
        "/api/v1/properties", json=property_body(**overrides), headers=api.headers()
    )


def _refused(api: ContractContext, field: str, **overrides: Any) -> dict[str, Any]:
    response = _post(api, **overrides)

    assert response.status_code == 400, response.text
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": field}
    assert api.repository.list_selectable() == ()
    return error


def test_Cenario1_1_CadastroComDoisResponsaveisEDetalheEListaComOsDois(
    api: ContractContext,
) -> None:
    created = _post(api, managers=_managers("user-20", "user-10", primary="user-10"))

    assert created.status_code == 201, created.text
    expected = [
        {"id": "user-10", "name": "Responsável user-10", "primary": True},
        {"id": "user-20", "name": "Responsável user-20", "primary": False},
    ]
    property_id = created.json()["data"]["id"]
    detail = api.client.get(f"/api/v1/properties/{property_id}", headers=api.headers())
    listing = api.client.get("/api/v1/properties", headers=api.headers())

    for data in (created.json()["data"], detail.json()["data"], listing.json()["data"]["items"][0]):
        assert data["managers"] == expected
        assert (data["managerId"], data["managerName"]) == ("user-10", "Responsável user-10")


def test_Cenario1_2_ItemUnicoSemPrimaryEOPrincipal(api: ContractContext) -> None:
    created = _post(api, managers=[{"id": "user-20"}])

    assert created.status_code == 201
    assert created.json()["data"]["managers"] == [
        {"id": "user-20", "name": "Responsável user-20", "primary": True}
    ]


@pytest.mark.parametrize(
    "managers",
    [
        [{"id": "user-10"}, {"id": "user-20"}],
        [{"id": "user-10", "primary": False}, {"id": "user-20", "primary": False}],
        [{"id": "user-10", "primary": True}, {"id": "user-20", "primary": True}],
    ],
    ids=["sem-primary", "nenhum-principal", "dois-principais"],
)
def test_Cenario1_3_SemPrincipalOuComDoisRetorna400EmManagers(
    api: ContractContext, managers: list[dict[str, Any]]
) -> None:
    _refused(api, "managers", managers=managers)


def test_Cenario1_4_NaoCandidatoRetorna400NoItemSemExporOValor(api: ContractContext) -> None:
    error = _refused(api, "managers[1].id", managers=_managers("user-10", "user-90"))

    assert "user-90" not in str(error)


def test_Cenario1_4_UsuarioInexistenteRetorna400NoItem(api: ContractContext) -> None:
    _refused(api, "managers[0].id", managers=_managers("user-inexistente"))


def test_Cenario1_4_IdRepetidoRetorna400NoItem(api: ContractContext) -> None:
    error = _refused(
        api, "managers[2].id", managers=_managers("user-10", "user-20") + [{"id": "user-10"}]
    )

    assert "user-10" not in str(error)


def test_Cenario1_5_UsuariosForaDoArRetorna503SemGravar(api: ContractContext) -> None:
    api.managers.lookup_available = False

    response = _post(api)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert api.repository.list_selectable() == ()


def test_FR011_SeisResponsaveisRetorna400EmManagers(api: ContractContext) -> None:
    api.managers.candidate_ids = [f"user-{n}" for n in range(1, 7)]

    _refused(api, "managers", managers=_managers(*api.managers.candidate_ids))


def test_CincoResponsaveisSaoAceitos(api: ContractContext) -> None:
    api.managers.candidate_ids = [f"user-{n}" for n in range(1, 6)]

    response = _post(api, managers=_managers(*api.managers.candidate_ids))

    assert response.status_code == 201
    assert len(response.json()["data"]["managers"]) == 5


@pytest.mark.parametrize(
    ("managers", "field"),
    [(None, "managers"), ([], "managers"), ([{"id": ""}], "managers[0].id")],
    ids=["nulo", "vazio", "id-vazio"],
)
def test_ListaAusenteVaziaOuComIdVazioRetorna400(
    api: ContractContext, managers: Any, field: str
) -> None:
    _refused(api, field, managers=managers)


def test_D1_ManagerIdAntigoNoCorpoRetorna400(api: ContractContext) -> None:
    _refused(api, "managerId", managerId="user-10")


def test_D1_SemManagersEComManagerIdValeAFaltaDaLista(api: ContractContext) -> None:
    # A ordem da tabela de recusas de `createProperty`: a lista ausente vem antes.
    body = property_body(managerId="user-10")
    del body["managers"]

    response = api.client.post("/api/v1/properties", json=body, headers=api.headers())

    assert response.json()["error"]["details"] == {"field": "managers"}


def test_Borda_UsuariosForaDoArNaLeituraDevolveManagersSemName(api: ContractContext) -> None:
    property_id = _post(api, managers=_managers("user-10", "user-20")).json()["data"]["id"]
    api.managers.lookup_available = False

    detail = api.client.get(f"/api/v1/properties/{property_id}", headers=api.headers())
    listing = api.client.get("/api/v1/properties", headers=api.headers())

    assert detail.status_code == listing.status_code == 200
    for data in (detail.json()["data"], listing.json()["data"]["items"][0]):
        assert data["managers"] == [
            {"id": "user-10", "primary": True},
            {"id": "user-20", "primary": False},
        ]
        assert data["managerId"] == "user-10"
        assert "managerName" not in data


def test_FR007_ResponsavelGuardadoSoComOIdentificadorDoUsuario() -> None:
    # Os dados das pessoas ficam no Servico de Usuarios (principio III, FR-007).
    columns = {column.name for column in PropertyManagerModel.__table__.columns}

    assert columns == {"property_id", "user_id", "is_primary", "started_at"}


def test_FR007_ListPropertyManagersContinuaRepassandoOsCandidatos(api: ContractContext) -> None:
    # A busca de candidatos continua em `listPropertyManagerCandidates`; a regressao
    # completa fica em `test_property_form_contract.py`.
    app.dependency_overrides[get_property_manager_directory] = lambda: api.managers

    response = api.client.get("/api/v1/properties/managers?limit=2", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["items"] == [
        {"id": "user-10", "name": "Responsável user-10"},
        {"id": "user-20", "name": "Responsável user-20"},
    ]
    assert api.managers.calls == [(None, 2)]
