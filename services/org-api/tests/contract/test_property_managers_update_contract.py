"""Contrato HTTP de `updateProperty` com a lista de responsaveis (SPEC-013, T028).

Cenarios 2.1 a 2.7 da historia 2 (`RN-ORG-36` a `RN-ORG-39`, FR-011; ADR-017).
"""

from __future__ import annotations

from typing import Any

from property_contract_support import (
    READER_TOKEN,
    SCOPED_TOKEN,
    ContractContext,
    property_update_body,
)

from org_api.domain.audit import AuditAction


def _managers(*user_ids: str, primary: str | None = None) -> list[dict[str, Any]]:
    chosen = primary or user_ids[0]
    return [{"id": user_id, "primary": user_id == chosen} for user_id in user_ids]


def _put(
    api: ContractContext,
    property_id: str,
    managers: Any,
    if_match: str = '"v1"',
    token: str | None = None,
):  # type: ignore[no-untyped-def]
    headers = api.headers(token) if token else api.headers()
    headers["If-Match"] = if_match
    return api.raw_client.put(
        f"/api/v1/properties/{property_id}",
        json=property_update_body(managers=managers),
        headers=headers,
    )


def _roles(api: ContractContext, property_id: str) -> list[tuple[str, bool]]:
    data = api.client.get(f"/api/v1/properties/{property_id}", headers=api.headers()).json()["data"]
    return [(item["id"], item["primary"]) for item in data["managers"]]


def test_Cenario2_1_AcrescentaAdicionalMantemOPrincipalEConfereSoONovo(
    api: ContractContext,
) -> None:
    property_id = api.create()["id"]
    api.managers.lookup_calls.clear()

    response = _put(api, property_id, _managers("user-10", "user-20"))

    assert response.status_code == 200, response.text
    assert response.headers["ETag"] == '"v2"'
    assert _roles(api, property_id) == [("user-10", True), ("user-20", False)]
    # So o novo vai a conferencia, com o `propertyId` (SPEC-020).
    assert api.managers.lookup_calls[0] == (("user-20",), property_id)


def test_Cenario2_2_TrocaOPrincipalEMantemOAnteriorNumaSoEdicao(api: ContractContext) -> None:
    property_id = api.create(managers=_managers("user-10", "user-20"))["id"]

    response = _put(api, property_id, _managers("user-10", "user-20", primary="user-20"))

    assert response.status_code == 200
    assert _roles(api, property_id) == [("user-20", True), ("user-10", False)]


def test_Cenario2_3_RetirarOPrincipalSemIndicarOutroRetorna400(api: ContractContext) -> None:
    property_id = api.create(managers=_managers("user-10", "user-20"))["id"]

    response = _put(api, property_id, [{"id": "user-20"}, {"id": "user-30"}])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managers"}
    assert _roles(api, property_id) == [("user-10", True), ("user-20", False)]


def test_Cenario2_4_PropriedadeAtivaSemResponsaveisRetorna400(api: ContractContext) -> None:
    property_id = api.create()["id"]

    response = _put(api, property_id, [])

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managers"}
    assert _roles(api, property_id) == [("user-10", True)]


def test_Cenario2_5_VersaoDesatualizadaRetorna412ETrocaIncrementaAVersao(
    api: ContractContext,
) -> None:
    property_id = api.create()["id"]
    first = _put(api, property_id, _managers("user-10", "user-20"))

    stale = _put(api, property_id, _managers("user-10", "user-30"))

    assert first.headers["ETag"] == '"v2"'
    assert stale.status_code == 412
    assert stale.json()["error"]["code"] == "PRECONDITION_FAILED"
    assert _roles(api, property_id) == [("user-10", True), ("user-20", False)]


def test_Cenario2_6_SemPermissaoDeEdicaoRetorna403(api: ContractContext) -> None:
    property_id = api.create()["id"]

    response = _put(api, property_id, _managers("user-10", "user-20"), token=READER_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.properties.update"
    }
    assert _roles(api, property_id) == [("user-10", True)]


def test_Cenario2_6_PermissaoDeEdicaoSoComEscopoRetorna403(api: ContractContext) -> None:
    property_id = api.create()["id"]

    response = _put(api, property_id, _managers("user-10", "user-20"), token=SCOPED_TOKEN)

    assert response.status_code == 403


def test_Cenario2_7_SextoResponsavelRetorna400(api: ContractContext) -> None:
    api.managers.candidate_ids = [f"user-{n}" for n in range(1, 7)]
    property_id = api.create(managers=_managers(*api.managers.candidate_ids[:5]))["id"]

    response = _put(api, property_id, _managers(*api.managers.candidate_ids))

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "managers"}
    assert len(_roles(api, property_id)) == 5


def test_TrocaDosResponsaveisGeraOEventoDeAuditoria(api: ContractContext) -> None:
    property_id = api.create()["id"]

    _put(api, property_id, _managers("user-10", "user-20"))

    event = api.audit.list_events()[-1]
    assert event.action is AuditAction.PROPERTY_MANAGERS_CHANGED
    assert event.metadata["origin"] == "update"
