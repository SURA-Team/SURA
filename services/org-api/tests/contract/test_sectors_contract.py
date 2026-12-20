"""Contrato HTTP de listSectors e createSector e criterios de aceite da TASK-ORG-009 e
da TASK-ORG-021 que ja podem ser verificados nesta entrega."""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import (
    INVALID_TOKEN,
    READER_TOKEN,
    UNAVAILABLE_TOKEN,
    ContractContext,
)

from org_api.domain.audit import AuditAction

SECTOR_REQUIRED_FIELDS = {
    "id",
    "name",
    "type",
    "presence",
    "propertiesCount",
    "collaboratorsCount",
    "status",
}


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"name": "Recepção", "type": "operational"}
    body.update(overrides)
    return body


def _create(api: ContractContext, **overrides: Any) -> dict[str, Any]:
    response = api.client.post("/api/v1/sectors", json=_body(**overrides), headers=api.headers())
    assert response.status_code == 201, response.text
    return response.json()["data"]


def test_SetorComNomeIneditoECriadoAtivoComPresencaVazia(api: ContractContext) -> None:
    """TASK-ORG-021: o cadastro so com nome e tipo cria o setor, sem `jobTitles`."""

    response = api.client.post("/api/v1/sectors", json=_body(), headers=api.headers())

    assert response.status_code == 201
    data = response.json()["data"]
    assert SECTOR_REQUIRED_FIELDS <= data.keys()
    assert data["status"] == "active"
    assert data["presence"] == []
    assert data["propertiesCount"] == 0
    assert "jobTitles" not in data


def test_NomeJaUsadoComOutraCaixaOuAcentoRetorna409(api: ContractContext) -> None:
    _create(api, name="Recepção")

    responses = [
        api.client.post("/api/v1/sectors", json=_body(name=name), headers=api.headers())
        for name in ("RECEPÇÃO", "recepcao", "Recepcão")
    ]

    assert [response.status_code for response in responses] == [409, 409, 409]
    assert {response.json()["error"]["code"] for response in responses} == {
        "SECTOR_ALREADY_EXISTS"
    }


@pytest.mark.parametrize("job_title_ids", [[], ["job-title-SEGREDO"]])
def test_CadastroComJobTitleIdsRetorna400ENaoCriaOSetor(
    api: ContractContext,
    job_title_ids: list[str],
) -> None:
    """TASK-ORG-021: `jobTitleIds` e recusado como qualquer campo desconhecido."""

    response = api.client.post(
        "/api/v1/sectors",
        json=_body(jobTitleIds=job_title_ids),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"] == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "jobTitleIds"},
    }
    assert "SEGREDO" not in response.text
    listed = api.client.get("/api/v1/sectors", headers=api.headers(READER_TOKEN))
    assert listed.json()["data"]["pagination"]["totalItems"] == 0
    assert api.audit.list_events() == []


def test_CadastroComCampoDesconhecidoRetorna400(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/sectors",
        json=_body(presence=["hotels"]),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "presence"}


def test_CadastroGeraEventoDeAuditoria(api: ContractContext) -> None:
    data = _create(api)

    [event] = api.audit.list_events()
    assert event.action is AuditAction.SECTOR_CREATED
    assert event.resource_type == "sector"
    assert event.resource_id == data["id"]
    assert event.user_id == "admin-1"


def test_ListagemPaginadaComAtivosPrimeiro(api: ContractContext) -> None:
    for name in ("Reservas", "Alimentos", "Governança"):
        _create(api, name=name)

    response = api.client.get(
        "/api/v1/sectors",
        params={"page": 1, "pageSize": 2},
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert [item["name"] for item in data["items"]] == ["Alimentos", "Governança"]
    assert all("jobTitles" not in item for item in data["items"])
    assert data["pagination"] == {"page": 1, "pageSize": 2, "totalItems": 3, "totalPages": 2}


def test_ListagemRecusaParametroDesconhecido(api: ContractContext) -> None:
    response = api.client.get(
        "/api/v1/sectors",
        params={"desconhecido": "x"},
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "desconhecido"}


def test_CadastroSemPermissaoRetorna403ComAPermissaoExigida(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/sectors",
        json=_body(),
        headers=api.headers(READER_TOKEN),
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.sectors.create"
    }
    # Nenhum setor criado: so o acesso negado e auditado (TASK-AUTH-028).
    assert [event.action for event in api.audit.list_events()] == [AuditAction.ACCESS_FORBIDDEN]


def test_SemTokenRetorna401(api: ContractContext) -> None:
    assert api.client.get("/api/v1/sectors").status_code == 401
    assert api.resolver.calls == []


def test_TokenRecusadoRetorna401(api: ContractContext) -> None:
    response = api.client.get("/api/v1/sectors", headers=api.headers(INVALID_TOKEN))

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_AuthApiIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/sectors",
        json=_body(),
        headers=api.headers(UNAVAILABLE_TOKEN),
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
