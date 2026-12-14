"""Contrato HTTP das operacoes internas `checkUserPropertyManagerChange` e
`applyUserPropertyManagerChange` (SPEC-013, T046; ADR-040 e ADR-031).

Cobre os 409 (`USER_IS_LAST_PROPERTY_MANAGER`, `USER_IS_PRIMARY_PROPERTY_MANAGER` e
`OPERATION_ID_CONFLICT`), o 400 de `primaryManagers`, o aviso de limite e, pelo
ADR-031, o 401 sem token de servico valido e o 403 do servico fora de
`x-sura-consumidor`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from org_api.api.dependencies import (
    get_audit_trail,
    get_org_settings,
    get_property_manager_change_repository,
    get_property_repository,
)
from org_api.api.internal_auth import SERVICE_IDENTIFIER, get_service_token_verifier
from org_api.domain.audit import AuditAction
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyManagerChangeRepository,
    InMemoryPropertyRepository,
)
from org_api.main import app
from org_api.settings import load_org_settings

CHECK_URL = "/api/v1/property-managers/user-changes/check"
APPLY_URL = "/api/v1/property-managers/user-changes/{operation_id}"
NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
ISSUER = ServiceTokenIssuer()
A, B = "user-a", "user-b"


def _prop(property_id: str, document: str, *managers: tuple[str, bool]) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=document,
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=tuple(PropertyManagerAssignment(u, p, NOW) for u, p in managers),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@dataclass
class Internal:
    client: TestClient
    properties: InMemoryPropertyRepository
    audit: InMemoryAuditTrail


@pytest.fixture
def api() -> Iterator[Internal]:
    # P1 (A principal), P2 (A principal, B adicional) e P5 (cinco responsaveis).
    properties = InMemoryPropertyRepository(
        [
            _prop("p1", "11111111000111", (A, True)),
            _prop("p2", "22222222000122", (A, True), (B, False)),
            _prop(
                "p5",
                "33333333000133",
                ("u1", True),
                ("u2", False),
                ("u3", False),
                ("u4", False),
                ("u5", False),
            ),
            _prop("p6", "44444444000144", ("u6", True)),
        ]
    )
    changes = InMemoryPropertyManagerChangeRepository(properties)
    audit = InMemoryAuditTrail()
    app.dependency_overrides[get_property_repository] = lambda: properties
    app.dependency_overrides[get_property_manager_change_repository] = lambda: changes
    app.dependency_overrides[get_audit_trail] = lambda: audit
    try:
        yield Internal(TestClient(app), properties, audit)
    finally:
        app.dependency_overrides.clear()


def _body(user_id: str = B, kind: str = "transfer", **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {"userId": user_id, "kind": kind, "requestedBy": "user-admin"}
    if kind == "transfer":
        body.update({"originPropertyId": "p2", "destinationPropertyId": "p6"})
    body.update(overrides)
    return body


def _check(api: Internal, body: dict[str, Any], **kwargs: Any):  # type: ignore[no-untyped-def]
    return api.client.post(CHECK_URL, json=body, **kwargs)


def _apply(api: Internal, operation_id: str, body: dict[str, Any], **kwargs: Any):  # type: ignore[no-untyped-def]
    return api.client.put(APPLY_URL.format(operation_id=operation_id), json=body, **kwargs)


def _roles(api: Internal, property_id: str) -> list[tuple[str, bool]]:
    stored = api.properties.get_by_id(property_id)
    assert stored is not None
    return [(m.user_id, m.primary) for m in stored.data.managers]


def test_Cenario5_2_CheckCalculaSemGravarEApplyAplica(api: Internal) -> None:
    checked = _check(api, _body())

    assert checked.status_code == 200, checked.text
    assert checked.json() == {
        "success": True,
        "data": {
            "userId": B,
            "kind": "transfer",
            "effects": [
                {"propertyId": "p2", "propertyName": "Hotel p2", "change": "ended"},
                {"propertyId": "p6", "propertyName": "Hotel p6", "change": "added"},
            ],
            "warnings": [],
        },
    }
    assert _roles(api, "p2") == [(A, True), (B, False)]

    applied = _apply(api, "transfer-1", _body(), headers={"X-Correlation-ID": "corr-7"})

    assert applied.status_code == 200
    assert applied.json() == checked.json()
    assert _roles(api, "p2") == [(A, True)]
    assert _roles(api, "p6") == [("u6", True), (B, False)]
    events = api.audit.list_events()
    assert [(e.action, e.resource_id, e.correlation_id) for e in events] == [
        (AuditAction.PROPERTY_MANAGERS_CHANGED, "p2", "corr-7"),
        (AuditAction.PROPERTY_MANAGERS_CHANGED, "p6", "corr-7"),
    ]
    assert events[0].metadata["operationId"] == "transfer-1"


def test_Cenario5_1_InativarOUnicoResponsavelRetorna409ComAsPropriedades(api: Internal) -> None:
    for response in (
        _check(api, _body(A, "inactivation")),
        _apply(api, "inact-1", _body(A, "inactivation")),
    ):
        assert response.status_code == 409
        error = response.json()["error"]
        assert error["code"] == "USER_IS_LAST_PROPERTY_MANAGER"
        # `details.properties` com o nome, para o bloqueio na tela (SPEC-013, research D11).
        assert error["details"] == {
            "propertyIds": ["p1"],
            "properties": [{"propertyId": "p1", "propertyName": "Hotel p1"}],
        }

    assert _roles(api, "p2") == [(A, True), (B, False)]


def test_Cenario5_6_PrincipalSemNovoPrincipalRetorna409ComQuemFica(api: Internal) -> None:
    body = _body(A, originPropertyId="p2", destinationPropertyId="p6")

    response = _check(api, body)

    assert response.status_code == 409
    error = response.json()["error"]
    assert error["code"] == "USER_IS_PRIMARY_PROPERTY_MANAGER"
    assert error["details"] == {
        "properties": [
            {"propertyId": "p2", "propertyName": "Hotel p2", "remainingManagerIds": [B]}
        ]
    }


def test_Cenario5_5_ComONovoPrincipalConclui(api: Internal) -> None:
    body = _body(
        A,
        originPropertyId="p2",
        destinationPropertyId="p6",
        primaryManagers=[{"propertyId": "p2", "userId": B}],
    )

    response = _apply(api, "transfer-2", body)

    assert response.status_code == 200
    assert response.json()["data"]["effects"][0] == {
        "propertyId": "p2",
        "propertyName": "Hotel p2",
        "change": "ended",
        "newPrimaryUserId": B,
    }
    assert _roles(api, "p2") == [(B, True)]


def test_Cenario5_7_DestinoComCincoResponsaveisConcluiComAviso(api: Internal) -> None:
    response = _apply(api, "transfer-3", _body(destinationPropertyId="p5"))

    assert response.status_code == 200
    assert response.json()["data"]["warnings"] == [
        {"code": "PROPERTY_MANAGERS_LIMIT_REACHED", "propertyId": "p5", "propertyName": "Hotel p5"}
    ]
    assert len(_roles(api, "p5")) == 5


@pytest.mark.parametrize(
    "overrides",
    [
        {"primaryManagers": [{"propertyId": "p2", "userId": "user-de-fora"}]},
        {"primaryManagers": [{"propertyId": "p2", "userId": B}, {"propertyId": "p2", "userId": B}]},
        {"primaryManagers": [{"propertyId": "p2"}]},
        {"primaryManagers": None},
    ],
    ids=["quem-nao-fica", "repetida", "item-incompleto", "nulo"],
)
def test_Cenario5_8_PrimaryManagersInvalidoRetorna400(
    api: Internal, overrides: dict[str, Any]
) -> None:
    # Transferencia de A, principal da P2: so a origem e afetada (A tambem e o unico da P1).
    response = _check(api, _body(A, **overrides))

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "primaryManagers"}


@pytest.mark.parametrize(
    ("body", "field"),
    [
        (_body(originPropertyId=None), "originPropertyId"),
        (_body(destinationPropertyId="inexistente"), "destinationPropertyId"),
        (_body(A, "inactivation", originPropertyId="p2"), "originPropertyId"),
        (_body(kind="desligamento"), "kind"),
        (_body(requestedBy=""), "requestedBy"),
        (_body(extra=1), "extra"),
    ],
    ids=["sem-origem", "destino-inexistente", "inativacao-com-origem", "kind", "sem-autor", "extra"],
)
def test_EntradaInvalidaRetorna400(api: Internal, body: dict[str, Any], field: str) -> None:
    response = _check(api, body)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": field}


def test_ApplyRepetidoComOMesmoCorpoDevolveOMesmoResultado(api: Internal) -> None:
    first = _apply(api, "transfer-1", _body())
    second = _apply(api, "transfer-1", _body())

    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(api.audit.list_events()) == 2
    assert api.properties.get_by_id("p2").version == 2  # type: ignore[union-attr]


def test_ApplyRepetidoComOutroCorpoRetorna409OperationIdConflict(api: Internal) -> None:
    _apply(api, "transfer-1", _body())

    response = _apply(api, "transfer-1", _body(destinationPropertyId="p1"))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "OPERATION_ID_CONFLICT"


def test_RetomadaDaInativacaoPorOutraPessoaESemPrimaryManagersDevolveOMesmoResultado(
    api: Internal,
) -> None:
    # Revisao do QA no #150: a retomada de uma inativacao pendente vem de quem clicar de
    # novo e sem `primaryManagers`, porque o usuario ja saiu da lista (research D5).
    first = _apply(
        api, "inactivation-1", _body("u1", "inactivation", primaryManagers=[{"propertyId": "p5", "userId": "u2"}])
    )
    events = len(api.audit.list_events())

    second = _apply(api, "inactivation-1", _body("u1", "inactivation", requestedBy="user-admin-2"))

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(api.audit.list_events()) == events
    assert _roles(api, "p5")[0] == ("u2", True)


def test_ChaveMaiorQue64CaracteresRetorna400(api: Internal) -> None:
    response = _apply(api, "x" * 65, _body())

    assert response.status_code == 400


# Token de servico (ADR-031): exigido fora de `local` e `test`.


@pytest.fixture
def protected(api: Internal) -> Iterator[Internal]:
    settings = load_org_settings(
        {"SURA_ENV": "production", "SERVICE_CLIENT_SECRET": "segredo-de-teste"}
    )
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_org_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier
    yield api


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        _auth("nao-e-um-jwt"),
        _auth(ISSUER.issue(caller="usuarios", audience="usuarios")),
        _auth(ISSUER.issue(caller="usuarios", audience=SERVICE_IDENTIFIER, exp=1)),
        _auth(ServiceTokenIssuer().issue(caller="usuarios", audience=SERVICE_IDENTIFIER)),
    ],
    ids=["sem-token", "malformado", "aud-de-outro-servico", "expirado", "chave-desconhecida"],
)
@pytest.mark.parametrize("operation", ["check", "apply"])
def test_SemTokenDeServicoValidoRetorna401(
    protected: Internal, headers: dict[str, str], operation: str
) -> None:
    if operation == "check":
        response = _check(protected, _body(), headers=headers)
    else:
        response = _apply(protected, "transfer-1", _body(), headers=headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert _roles(protected, "p2") == [(A, True), (B, False)]


@pytest.mark.parametrize("operation", ["check", "apply"])
def test_ServicoForaDosConsumidoresRetorna403(protected: Internal, operation: str) -> None:
    headers = _auth(ISSUER.issue(caller="arquivos", audience=SERVICE_IDENTIFIER))

    if operation == "check":
        response = _check(protected, _body(), headers=headers)
    else:
        response = _apply(protected, "transfer-1", _body(), headers=headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert _roles(protected, "p2") == [(A, True), (B, False)]


def test_ComOTokenDoServicoDeUsuariosAOperacaoSegue(protected: Internal) -> None:
    token = ISSUER.issue(caller="usuarios", audience=SERVICE_IDENTIFIER)

    response = _apply(protected, "transfer-1", _body(), headers=_auth(token))

    assert response.status_code == 200
    assert _roles(protected, "p2") == [(A, True)]
