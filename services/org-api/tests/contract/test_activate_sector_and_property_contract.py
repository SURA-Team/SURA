"""Contrato HTTP de activateSector e activateProperty e criterios de aceite da
TASK-ORG-023 (RN-ORG-10, RN-ORG-27 a RN-ORG-31, RN-ORG-70, RN-ORG-71, ADR-017).

Com a SPEC-013 (T036), a reativacao e a inativacao da propriedade tratam a lista de
responsaveis `managers` (cenarios 3.1 a 3.3; ADR-040).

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


def _managers(*user_ids: str) -> list[dict[str, Any]]:
    """Lista de responsaveis no corpo; o primeiro e o principal."""

    return [{"id": user_id, "primary": index == 0} for index, user_id in enumerate(user_ids)]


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
        json={"managers": _managers("user-20")} if body is None else body,
        headers=_headers(api, if_match, token),
    )


def _property(api: ContractContext, property_id: str) -> dict[str, Any]:
    return api.raw_client.get(
        f"/api/v1/properties/{property_id}", headers=api.headers()
    ).json()["data"]


def _manager_ids(data: dict[str, Any]) -> list[tuple[str, bool]]:
    return [(item["id"], item["primary"]) for item in data.get("managers", [])]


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
    assert _manager_ids(data) == [("user-20", True)]
    assert _property(api, property_id)["status"] == "active"


def test_Cenario3_1_ReativacaoComDoisResponsaveisEUmPrincipal(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    response = _activate_property(
        api, property_id, '"v2"', {"managers": _managers("user-30", "user-20")}
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["status"] == "active"
    assert data["managers"] == [
        {"id": "user-30", "name": "Responsável user-30", "primary": True},
        {"id": "user-20", "name": "Responsável user-20", "primary": False},
    ]
    assert (data["managerId"], data["managerName"]) == ("user-30", "Responsável user-30")


def test_PropriedadeReativadaNaoRecuperaOResponsavelAnterior(api: ContractContext) -> None:
    property_id = _inactive_property(api, managers=_managers("user-10"))

    response = _activate_property(api, property_id, '"v2"', {"managers": _managers("user-30")})

    assert _manager_ids(response.json()["data"]) == [("user-30", True)]
    assert _manager_ids(_property(api, property_id)) == [("user-30", True)]


@pytest.mark.parametrize("status", ["active", "implementation"])
def test_Cenario3_3_ReativacaoDePropriedadeNaoInativaRetorna409PropertyNotInactive(
    api: ContractContext, status: str
) -> None:
    property_id = api.create(status=status)["id"]

    response = _activate_property(api, property_id, '"v1"')

    assert response.status_code == 409
    assert _error(response)["code"] == "PROPERTY_NOT_INACTIVE"
    assert _error(response)["message"] == "A propriedade não está inativa."
    stored = _property(api, property_id)
    assert (stored["status"], _manager_ids(stored)) == (status, [("user-10", True)])


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "managers"),
        ({"managers": []}, "managers"),
        ({"managers": None}, "managers"),
        ({"managers": [{"id": ""}]}, "managers[0].id"),
        ({"managers": [{"id": "x" * 65}]}, "managers[0].id"),
        ({"managers": _managers("user-20", "user-30") + [{"id": "user-20"}]}, "managers[2].id"),
        ({"managers": [{"id": "user-20"}, {"id": "user-30"}]}, "managers"),
        ({"managers": _managers("user-20", "user-90")}, "managers[1].id"),
        ({"managers": _managers("user-20", "user-99")}, "managers[1].id"),
        ({"managers": _managers(*[f"user-{n}" for n in range(1, 7)])}, "managers"),
        ({"managers": _managers("user-20"), "managerId": "user-20"}, "managerId"),
        ({"managers": _managers("user-20"), "status": "implementation"}, "status"),
    ],
    ids=[
        "ausente",
        "vazio",
        "nulo",
        "id-vazio",
        "id-longo",
        "repetido",
        "sem-principal",
        "nao-candidato",
        "inexistente",
        "seis",
        "managerId-antigo",
        "campo-desconhecido",
    ],
)
def test_Cenario3_2_ReativacaoComCorpoInvalidoRetorna400(
    api: ContractContext, body: dict[str, Any], field: str
) -> None:
    property_id = _inactive_property(api)

    response = _activate_property(api, property_id, '"v2"', body)

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": field}
    # A recusa nao expoe o valor recebido (ADR-011).
    assert "user-90" not in response.text and "user-99" not in response.text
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


def test_ReativacaoDePropriedadeGeraEventosDeAuditoria(api: ContractContext) -> None:
    property_id = _inactive_property(api)

    _activate_property(api, property_id, '"v2"')

    events = [event for event in api.audit.list_events() if event.resource_type == "property"]
    assert [event.action for event in events] == [
        AuditAction.PROPERTY_CREATED,
        AuditAction.PROPERTY_INACTIVATED,
        AuditAction.PROPERTY_ACTIVATED,
        AuditAction.PROPERTY_MANAGERS_CHANGED,
    ]
    assert (events[-2].resource_id, events[-2].user_id) == (property_id, "admin-1")
    assert events[-2].success is True
    assert events[-1].metadata["origin"] == "activate"


def test_InativacaoEncerraOsResponsaveisEAPropriedadeInativaSaiSemManagers(
    api: ContractContext,
) -> None:
    # RN-ORG-21 e RN-ORG-40: os responsaveis sao encerrados; RN-ORG-23: o encerramento fica
    # na auditoria (SPEC-013, T036).
    property_id = api.create(managers=_managers("user-10", "user-20"))["id"]

    inactivated = api.raw_client.post(
        f"/api/v1/properties/{property_id}/inactivate", headers=_headers(api, '"v1"')
    )

    assert inactivated.status_code == 200
    for data in (inactivated.json()["data"], _property(api, property_id)):
        assert {"managers", "managerId", "managerName"}.isdisjoint(data)
    listing = api.raw_client.get(
        "/api/v1/properties?status=inactive", headers=api.headers()
    ).json()["data"]
    assert [
        {"managers", "managerId", "managerName"}.isdisjoint(item) for item in listing["items"]
    ] == [True]
    event = [e for e in api.audit.list_events() if e.resource_type == "property"][-1]
    assert event.action is AuditAction.PROPERTY_INACTIVATED
    ended = event.metadata["endedResponsibilities"]
    assert [(item["userId"], item["origin"]) for item in ended] == [
        ("user-10", "inactivateProperty"),
        ("user-20", "inactivateProperty"),
    ]


def test_ReativacaoExigeNovosResponsaveisDepoisDoEncerramento(api: ContractContext) -> None:
    property_id = _inactive_property(api, managers=_managers("user-10"))

    without = _activate_property(api, property_id, '"v2"', {})
    with_manager = _activate_property(api, property_id, '"v2"', {"managers": _managers("user-10")})

    assert (without.status_code, _error(without)["details"]) == (400, {"field": "managers"})
    assert with_manager.status_code == 200
    assert _manager_ids(with_manager.json()["data"]) == [("user-10", True)]


# --- Conferencia dos responsaveis (lookupUsersByIds) ---------------------------------------


def test_CadastroComResponsavelQueNaoECandidatoRetorna400NoItem(api: ContractContext) -> None:
    response = api.client.post(
        "/api/v1/properties",
        json=property_body(managers=_managers("user-10", "user-99")),
        headers=api.headers(),
    )

    assert response.status_code == 400
    assert _error(response)["code"] == "VALIDATION_ERROR"
    assert _error(response)["details"] == {"field": "managers[1].id"}
    assert api.repository.list_selectable() == ()


def test_CadastroComUsuariosForaDoArRetorna503SemGravar(api: ContractContext) -> None:
    api.managers.available = False

    response = api.client.post("/api/v1/properties", json=property_body(), headers=api.headers())

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    assert api.repository.list_selectable() == ()


def test_EdicaoQueAcrescentaQuemNaoECandidatoRetorna400(api: ContractContext) -> None:
    property_id = api.create()["id"]

    response = api.raw_client.put(
        f"/api/v1/properties/{property_id}",
        json=property_update_body(managers=_managers("user-10", "user-99")),
        headers=_headers(api, '"v1"'),
    )

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "managers[1].id"}
    assert _manager_ids(_property(api, property_id)) == [("user-10", True)]


def test_ReativacaoComUsuariosForaDoArRetorna503SemReativar(api: ContractContext) -> None:
    property_id = _inactive_property(api)
    api.managers.available = False

    response = _activate_property(api, property_id, '"v2"')

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"
    api.managers.available = True
    assert _property(api, property_id)["status"] == "inactive"


def test_ReativacaoConfereComOPropertyIdECadastroSemEle(api: ContractContext) -> None:
    # SPEC-020: a conferencia leva o `propertyId` na reativacao, e nao no cadastro.
    property_id = _inactive_property(api)
    api.managers.lookup_calls.clear()

    _activate_property(api, property_id, '"v2"', {"managers": _managers("user-20", "user-30")})

    assert api.managers.lookup_calls[0] == (("user-20", "user-30"), property_id)
