"""Contrato HTTP de activateSector e activateProperty e criterios de aceite da
TASK-ORG-023 (RN-ORG-10, RN-ORG-27 a RN-ORG-31, RN-ORG-70, RN-ORG-71, ADR-017).

Os testes usam o `raw_client`, que nao completa o `If-Match`, para exercitar o header.
"""

from __future__ import annotations

from typing import Any

import pytest
from property_contract_support import (
    ADMIN_TOKEN,
    READER_TOKEN,
    ContractContext,
    property_body,
    property_update_body,
)

from org_api.domain.audit import AuditAction
from org_api.domain.property import PropertyType


def _headers(api: ContractContext, if_match: str | None, token: str = ADMIN_TOKEN) -> dict[str, str]:
    headers = api.headers(token)
    if if_match is not None:
        headers["If-Match"] = if_match
    return headers


def _error(response) -> dict[str, Any]:  # type: ignore[no-untyped-def]
    return response.json()["error"]


# --- Setor -------------------------------------------------------------------------------


def _inactive_sector(api: ContractContext) -> str:
    """Cria e inativa um setor; o `ETag` atual fica `"v2"`."""

    created = api.raw_client.post(
        "/api/v1/sectors", json={"name": "Recepção", "type": "operational"}, headers=api.headers()
    )
    assert created.status_code == 201, created.text
    sector_id = created.json()["data"]["id"]
    inactivated = api.raw_client.post(
        f"/api/v1/sectors/{sector_id}/inactivate", headers=_headers(api, '"v1"')
    )
    assert inactivated.status_code == 200, inactivated.text
    return sector_id


def _activate_sector(api: ContractContext, sector_id: str, if_match: str | None, **kwargs: Any):
    return api.raw_client.post(
        f"/api/v1/sectors/{sector_id}/activate", headers=_headers(api, if_match, **kwargs)
    )


def _sector(api: ContractContext, sector_id: str) -> dict[str, Any]:
    return api.raw_client.get(f"/api/v1/sectors/{sector_id}", headers=api.headers()).json()["data"]


def test_ReativacaoDeSetorDevolveOSetorAtivoComONovoETag(api: ContractContext) -> None:
    sector_id = _inactive_sector(api)

    response = _activate_sector(api, sector_id, '"v2"')

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v3"'
    data = response.json()["data"]
    assert (data["id"], data["status"]) == (sector_id, "active")
    assert {"id", "name", "type", "presence", "propertiesCount", "status"} <= data.keys()
    assert _sector(api, sector_id)["status"] == "active"


def test_SetorReativadoNaoVoltaANenhumTipoDePropriedade(api: ContractContext) -> None:
    created = api.raw_client.post(
        "/api/v1/sectors", json={"name": "Recepção", "type": "operational"}, headers=api.headers()
    ).json()["data"]
    # O setor esteve no tipo hotel e saiu dele antes da inativacao (RN-ORG-61).
    api.type_sectors.replace(PropertyType.HOTEL, (created["id"],), expected_version=1)
    api.type_sectors.replace(PropertyType.HOTEL, (), expected_version=2)
    url = "/api/v1/property-types/hotel/sectors"
    api.raw_client.post(
        f"/api/v1/sectors/{created['id']}/inactivate", headers=_headers(api, '"v1"')
    )

    response = _activate_sector(api, created["id"], '"v2"')

    assert response.status_code == 200
    assert response.json()["data"]["presence"] == []
    assert response.json()["data"]["propertiesCount"] == 0
    hotel = api.raw_client.get(url, headers=api.headers()).json()["data"]
    assert created["id"] not in [item["id"] for item in hotel["sectors"]]


def test_ReativacaoDeSetorAtivoRetorna409SectorAlreadyActive(api: ContractContext) -> None:
    created = api.raw_client.post(
        "/api/v1/sectors", json={"name": "Recepção", "type": "operational"}, headers=api.headers()
    ).json()["data"]

    response = _activate_sector(api, created["id"], '"v1"')

    assert response.status_code == 409
    assert _error(response)["code"] == "SECTOR_ALREADY_ACTIVE"
    assert _error(response)["message"] == "O setor já está ativo."


def test_ReativacaoDeSetorSemPermissaoRetorna403SemAlterar(api: ContractContext) -> None:
    sector_id = _inactive_sector(api)

    response = _activate_sector(api, sector_id, '"v2"', token=READER_TOKEN)

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert _error(response)["details"] == {"requiredPermission": "structures.sectors.update"}
    assert _sector(api, sector_id)["status"] == "inactive"


def test_ReativacaoDeSetorInexistenteRetorna404(api: ContractContext) -> None:
    response = _activate_sector(api, "sector-inexistente", '"v1"')

    assert response.status_code == 404
    assert _error(response)["code"] == "SECTOR_NOT_FOUND"


def test_ReativacaoDeSetorSemIfMatchRetorna428EDesatualizado412(api: ContractContext) -> None:
    sector_id = _inactive_sector(api)

    missing = _activate_sector(api, sector_id, None)
    stale = _activate_sector(api, sector_id, '"v1"')

    assert (missing.status_code, _error(missing)["code"]) == (428, "PRECONDITION_REQUIRED")
    assert (stale.status_code, _error(stale)["code"]) == (412, "PRECONDITION_FAILED")
    assert _sector(api, sector_id)["status"] == "inactive"


def test_SetorReativadoVoltaAListagem(api: ContractContext) -> None:
    sector_id = _inactive_sector(api)
    _activate_sector(api, sector_id, '"v2"')

    listing = api.raw_client.get("/api/v1/sectors", headers=api.headers()).json()["data"]

    assert [item["id"] for item in listing["items"]] == [sector_id]


def test_ReativacaoDeSetorGeraEventoDeAuditoria(api: ContractContext) -> None:
    sector_id = _inactive_sector(api)

    _activate_sector(api, sector_id, '"v2"')

    events = [event for event in api.audit.list_events() if event.resource_type == "sector"]
    assert [event.action for event in events] == [
        AuditAction.SECTOR_CREATED,
        AuditAction.SECTOR_INACTIVATED,
        AuditAction.SECTOR_ACTIVATED,
    ]
    assert (events[-1].resource_id, events[-1].user_id) == (sector_id, "admin-1")
    assert events[-1].success is True


# --- Propriedade ---------------------------------------------------------------------------


def _inactive_property(api: ContractContext, **overrides: Any) -> str:
    """Cria e inativa uma propriedade; o `ETag` atual fica `"v2"`."""

    property_id = api.create(**overrides)["id"]
    inactivated = api.raw_client.post(
        f"/api/v1/properties/{property_id}/inactivate", headers=_headers(api, '"v1"')
    )
    assert inactivated.status_code == 200, inactivated.text
    return property_id


def _activate_property(
    api: ContractContext,
    property_id: str,
    if_match: str | None,
    body: dict[str, Any] | None = None,
    token: str = ADMIN_TOKEN,
):
    return api.raw_client.post(
        f"/api/v1/properties/{property_id}/activate",
        json={"managerId": "user-20"} if body is None else body,
        headers=_headers(api, if_match, token),
    )


def _property(api: ContractContext, property_id: str) -> dict[str, Any]:
    return api.raw_client.get(
        f"/api/v1/properties/{property_id}", headers=api.headers()
    ).json()["data"]


@pytest.mark.parametrize("status", ["active", "implementation"])
def test_ReativacaoDePropriedadeDevolveAtivaComONovoResponsavelEETag(
    api: ContractContext, status: str
) -> None:
    property_id = _inactive_property(api, status=status)

    response = _activate_property(api, property_id, '"v2"')

    assert response.status_code == 200
    assert response.headers["ETag"] == '"v3"'
    data = response.json()["data"]
    assert (data["id"], data["status"], data["managerId"]) == (property_id, "active", "user-20")
    assert _property(api, property_id)["status"] == "active"


def test_PropriedadeReativadaNaoRecuperaOResponsavelAnterior(api: ContractContext) -> None:
    property_id = _inactive_property(api, managerId="user-10")

    response = _activate_property(api, property_id, '"v2"', {"managerId": "user-30"})

    assert response.json()["data"]["managerId"] == "user-30"
    assert _property(api, property_id)["managerId"] == "user-30"


@pytest.mark.parametrize("status", ["active", "implementation"])
def test_ReativacaoDePropriedadeNaoInativaRetorna409PropertyNotInactive(
    api: ContractContext, status: str
) -> None:
    property_id = api.create(status=status)["id"]

    response = _activate_property(api, property_id, '"v1"')

    assert response.status_code == 409
    assert _error(response)["code"] == "PROPERTY_NOT_INACTIVE"
    assert _error(response)["message"] == "A propriedade não está inativa."
    stored = _property(api, property_id)
    assert (stored["status"], stored["managerId"]) == (status, "user-10")


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "managerId"),
        ({"managerId": ""}, "managerId"),
        ({"managerId": None}, "managerId"),
        ({"managerId": "x" * 65}, "managerId"),
        ({"managerId": "user-20", "status": "implementation"}, "status"),
    ],
    ids=["ausente", "vazio", "nulo", "longo", "campo-desconhecido"],
)
def test_ReativacaoDePropriedadeComCorpoInvalidoRetorna400(
    api: ContractContext, body: dict[str, Any], field: str
) -> None:
    property_id = _inactive_property(api)

    response = _activate_property(api, property_id, '"v2"', body)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field}
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoDePropriedadeSemCorpoRetorna400(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    response = api.raw_client.post(
        f"/api/v1/properties/{property_id}/activate", headers=_headers(api, '"v2"')
    )

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoDePropriedadeSemPermissaoRetorna403SemAlterar(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    response = _activate_property(api, property_id, '"v2"', token=READER_TOKEN)

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
    assert _error(response)["details"] == {"requiredPermission": "structures.properties.update"}
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoDePropriedadeInexistenteRetorna404(api: ContractContext) -> None:
    response = _activate_property(api, "property-inexistente", '"v1"')

    assert response.status_code == 404
    assert _error(response)["code"] == "PROPERTY_NOT_FOUND"


def test_ReativacaoDePropriedadeSemIfMatchRetorna428EDesatualizado412(
    api: ContractContext,
) -> None:
    property_id = _inactive_property(api)

    missing = _activate_property(api, property_id, None)
    stale = _activate_property(api, property_id, '"v1"')

    assert (missing.status_code, _error(missing)["code"]) == (428, "PRECONDITION_REQUIRED")
    assert (stale.status_code, _error(stale)["code"]) == (412, "PRECONDITION_FAILED")
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoDePropriedadeGeraEventoDeAuditoria(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    _activate_property(api, property_id, '"v2"')

    events = [event for event in api.audit.list_events() if event.resource_type == "property"]
    assert [event.action for event in events] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_INACTIVATED,
        AuditAction.PROPERTY_ACTIVATED,
    ]
    assert (events[-1].resource_id, events[-1].user_id) == (property_id, "admin-1")
    assert events[-1].success is True


def test_InativacaoEncerraOResponsavelEAPropriedadeInativaSaiSemManagerId(
    api: ContractContext,
) -> None:
    # RN-ORG-21: o responsavel e encerrado; RN-ORG-23: o historico fica na auditoria.
    property_id = api.create(managerId="user-10")["id"]

    inactivated = api.raw_client.post(
        f"/api/v1/properties/{property_id}/inactivate", headers=_headers(api, '"v1"')
    )

    assert inactivated.status_code == 200
    assert "managerId" not in inactivated.json()["data"]
    assert "managerId" not in _property(api, property_id)
    listing = api.raw_client.get(
        "/api/v1/properties?status=inactive", headers=api.headers()
    ).json()["data"]
    assert ["managerId" in item for item in listing["items"]] == [False]
    event = [e for e in api.audit.list_events() if e.resource_type == "property"][-1]
    assert event.action is AuditAction.PROPERTY_INACTIVATED
    assert event.metadata["endedResponsibility"]["userId"] == "user-10"
    assert event.metadata["endedResponsibility"]["origin"] == "inactivateProperty"


def test_ReativacaoExigeNovoResponsavelDepoisDoEncerramento(api: ContractContext) -> None:
    property_id = _inactive_property(api, managerId="user-10")

    without = _activate_property(api, property_id, '"v2"', {})
    with_manager = _activate_property(api, property_id, '"v2"', {"managerId": "user-10"})

    assert (without.status_code, _error(without)["details"]) == (400, {"field": "managerId"})
    assert with_manager.status_code == 200
    assert with_manager.json()["data"]["managerId"] == "user-10"


# --- Conferencia do responsavel (listPropertyManagerCandidates) --------------------------


def test_CadastroComResponsavelQueNaoECandidatoRetorna400NoManagerId(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties", json=property_body(managerId="user-99"), headers=api.headers()
    )

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": "managerId"}
    assert api.repository.list_selectable() == ()


def test_CadastroComUsuariosForaDoArRetorna503SemGravar(api: ContractContext) -> None:
    api.managers.available = False

    response = api.client.post("/api/v1/properties", json=property_body(), headers=api.headers())

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.repository.list_selectable() == ()


def test_EdicaoQueTrocaParaQuemNaoECandidatoRetorna400(api: ContractContext) -> None:
    property_id = api.create()["id"]

    response = api.raw_client.put(
        f"/api/v1/properties/{property_id}",
        json=property_update_body(managerId="user-99"),
        headers=_headers(api, '"v1"'),
    )

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "managerId"}
    assert _property(api, property_id)["managerId"] == "user-10"


def test_ReativacaoComQuemNaoECandidatoRetorna400SemReativar(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    response = _activate_property(api, property_id, '"v2"', {"managerId": "user-99"})

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "managerId"}
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoComUsuariosForaDoArRetorna503SemReativar(api: ContractContext) -> None:
    property_id = _inactive_property(api)
    api.managers.available = False

    response = _activate_property(api, property_id, '"v2"')

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert _property(api, property_id)["status"] == "inactive"
