"""`cancelPendingInvitations` do contrato de Usuarios (SPEC-010, cenarios 2.1 a 2.4)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from pending_cancellations_support import Api, body, running_api
from sqlalchemy import select

from users_api.infrastructure.database import (
    InvitationCancellationModel,
    InvitationEventModel,
)

ORIGIN = {
    "operation": "inactivateProperty",
    "resourceType": "property",
    "resourceId": "property-1",
}
KEY = body()["operationKey"]


@pytest.fixture
def api() -> Iterator[Api]:
    with running_api() as api:
        yield api


def test_Cenario21e24_CancelaOsConvitesDoAlvoEDevolveAQuantidade(api: Api) -> None:
    response = api.cancel()

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"operationKey": KEY, "cancelledCount": 2},
    }
    # Cenario 2.3: as outras situacoes e os convites fora do alvo nao mudam.
    assert api.statuses() == {
        "u-convidado": "invitation_cancelled",
        "u-expirado": "invitation_cancelled",
        "u-outra": "invited",
        "u-ativo": "active",
        "u-cancelado": "invitation_cancelled",
    }


def test_Cenario21e24_GravaMotivoOrigemEChaveEmCadaConvite(api: Api) -> None:
    api.cancel()

    with api.factory() as session:
        records = list(session.scalars(select(InvitationCancellationModel)))
        events = list(session.scalars(select(InvitationEventModel)))
    assert {record.user_id for record in records} == {"u-convidado", "u-expirado"}
    for record in records:
        assert (record.operation_key, record.reason) == (KEY, "property_inactivated")
        assert (
            record.origin_operation,
            record.origin_resource_type,
            record.origin_resource_id,
        ) == tuple(ORIGIN.values())
        assert record.requested_by == "quem-inativou"
    assert {(event.user_id, event.type) for event in events} == {
        ("u-convidado", "cancelled"),
        ("u-expirado", "cancelled"),
    }
    for event in events:
        assert event.details["reason"] == "property_inactivated"
        assert event.details["origin"] == ORIGIN
        assert event.details["operationKey"] == KEY
    assert {call[2] for call in api.revoker.calls} == {"corr-1"}


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ({"sectorId": "reception"}, 2),
        ({"jobTitleId": "cook"}, 1),
        ({"sectorId": "reception", "propertyIds": ["property-2"]}, 1),
        ({"sectorId": "reception", "jobTitleId": "cook"}, 0),
    ],
)
def test_Cenario22_AceitaAsFormasDeAlvo(api: Api, target: dict[str, Any], expected: int) -> None:
    response = api.cancel(targets=[target])

    assert response.status_code == 200
    assert response.json()["data"]["cancelledCount"] == expected


def test_NenhumDadoPessoalNaRespostaNemNaAuditoria(api: Api) -> None:
    response = api.cancel()

    assert len(api.audit.events) == 4
    for text in (response.text, *(str(event) for event in api.audit.events)):
        assert "@" not in text


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"operationKey": ""}, "operationKey"),
        ({"operationKey": "k" * 65}, "operationKey"),
        ({"reason": "outro"}, "reason"),
        ({"origin": ORIGIN | {"operation": "deleteJobTitle"}}, "operation"),
        ({"origin": ORIGIN | {"resourceType": "outro"}}, "resourceType"),
        ({"origin": ORIGIN | {"resourceId": "r" * 256}}, "resourceId"),
        ({"origin": ORIGIN | {"extra": 1}}, "extra"),
        ({"targets": []}, "targets"),
        ({"targets": [{"sectorId": "s"}] * 101}, "targets"),
        # Sem campo, o alvo alcancaria todos os convites; o nulo tambem o ampliaria.
        ({"targets": [{}]}, "targets"),
        ({"targets": [{"sectorId": "s", "propertyIds": None}]}, "propertyIds"),
        ({"targets": [{"sectorId": "s", "propertyIds": []}]}, "propertyIds"),
        ({"targets": [{"propertyIds": [f"p-{i}" for i in range(1001)]}]}, "propertyIds"),
        ({"targets": [{"sectorId": ""}]}, "sectorId"),
        ({"targets": [{"userId": "u-convidado"}]}, "userId"),
        ({"extra": True}, "extra"),
    ],
)
def test_CorpoForaDoContratoRetorna400SemCancelar(
    api: Api, changes: dict[str, Any], field: str
) -> None:
    before = api.statuses()

    response = api.cancel(**changes)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}
    assert api.statuses() == before


@pytest.mark.parametrize("missing", ["operationKey", "reason", "origin", "targets"])
def test_CampoObrigatorioAusenteRetorna400(api: Api, missing: str) -> None:
    content = body()
    del content[missing]

    response = api.post(content)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": missing}


def test_ParametroDeConsultaERecusado(api: Api) -> None:
    assert api.post(body(), params={"page": 1}).status_code == 400


def test_AceitaOsLimitesDoContrato(api: Api) -> None:
    targets: list[dict[str, Any]] = [{"sectorId": f"s-{i}"} for i in range(99)]
    targets.append({"propertyIds": ["property-1", *(f"p-{i}" for i in range(999))]})

    response = api.cancel(operationKey="k" * 64, targets=targets)

    assert response.status_code == 200
    assert response.json()["data"] == {"operationKey": "k" * 64, "cancelledCount": 2}
