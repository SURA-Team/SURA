"""Cancelamento dos convites ao concluir, pela ligacao real do org-api (SPEC-010, T037).

Cenarios 2.1, 2.2 e 2.5, com o corpo enviado conferido contra o contrato de Usuarios e as
respostas da tabela de D22. O Servico de Usuarios e simulado no transporte HTTP (ADR-021).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml
from inactivation_blocks_support import OPERATIONS, BlockedOperation, request
from structure_integration_support import IntegrationContext, integration_context

from org_api.domain.audit import AuditAction

CONTRACT = (
    Path(__file__).resolve().parents[4] / "docs/04-contratos/openapi/usuarios.openapi.yaml"
)
CANCELLING = [name for name in OPERATIONS if name != "deleteJobTitle"]
REASONS = {
    "inactivateProperty": ("property_inactivated", "property"),
    "inactivateSector": ("sector_inactivated", "sector"),
    "inactivateJobTitle": ("job_title_inactivated", "job_title"),
    "replacePropertyTypeSectors": ("sector_removed_from_property_type", "property_type"),
    "replaceSectorJobTitles": ("job_title_removed_from_sector", "sector"),
}
EVENT = AuditAction.INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE


@pytest.fixture
def integ() -> Iterator[IntegrationContext]:
    yield from integration_context()


@pytest.fixture(scope="module")
def schemas() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))["components"]["schemas"]


def _expected_target(name: str, operation: BlockedOperation) -> dict[str, Any]:
    state = operation.state()

    return {
        "inactivateProperty": lambda: {"propertyIds": [state.property_id]},
        "inactivateSector": lambda: {"sectorId": state.sector_id},
        "inactivateJobTitle": lambda: {"jobTitleId": state.job_title_id},
        "replacePropertyTypeSectors": lambda: {
            "sectorId": state.sector_ids[0],
            "propertyIds": ["property-1"],
        },
        "replaceSectorJobTitles": lambda: {
            "sectorId": state.sector_id,
            "jobTitleId": state.job_title_ids[0],
        },
    }[name]()


def _error(status: int, code: str) -> httpx.Response:
    return httpx.Response(status, json={"success": False, "error": {"code": code}})


@pytest.mark.parametrize("name", CANCELLING)
def test_Cenarios21E22_OPedidoDeCancelamentoSegueOContrato(
    integ: IntegrationContext, schemas: dict[str, Any], name: str
) -> None:
    operation = OPERATIONS[name](integ)
    target = _expected_target(name, operation)

    response = request(integ, operation, operation.etag)

    assert response.status_code == 200, response.text
    [body] = integ.users.cancellations
    reason, resource_type = REASONS[name]
    assert body["targets"] == [target]
    assert body["reason"] == reason
    assert (body["origin"]["operation"], body["origin"]["resourceType"]) == (name, resource_type)
    assert body["origin"]["resourceId"] in operation.path
    schema = schemas["PendingInvitationCancellationInput"]
    assert set(schema["required"]) <= set(body) <= set(schema["properties"])
    assert reason in _enum(schemas, schema["properties"]["reason"])


def _enum(schemas: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    reference = schema.get("$ref")

    return (schemas[reference.rsplit("/", 1)[1]] if reference else schema)["enum"]


@pytest.mark.parametrize("name", CANCELLING)
def test_Cenario21_OCancelamentoEAUltimaChamadaAntesDaGravacao(
    integ: IntegrationContext, name: str
) -> None:
    operation = OPERATIONS[name](integ)
    before = operation.state()
    seen: list[object] = []

    def on_cancel(received: httpx.Request) -> httpx.Response:
        seen.append(operation.state())
        return integ.users.cancel(received)

    integ.users.on_cancel = on_cancel

    assert request(integ, operation, operation.etag).status_code == 200
    assert seen == [before]
    assert operation.state() != before


@pytest.mark.parametrize("name", OPERATIONS)
def test_Cenario25_NaRecusaNadaECancelado(integ: IntegrationContext, name: str) -> None:
    operation = OPERATIONS[name](integ)
    operation.block()
    before = operation.state()

    assert request(integ, operation, operation.etag).status_code == 409
    assert integ.users.cancellations == []
    assert operation.state() == before


def test_AExclusaoDoCargoNaoCancelaConvites(integ: IntegrationContext) -> None:
    operation = OPERATIONS["deleteJobTitle"](integ)

    assert request(integ, operation, operation.etag).status_code == 204
    assert integ.users.cancellations == []


@pytest.mark.parametrize("name", CANCELLING)
@pytest.mark.parametrize(
    ("status", "code", "calls", "outcome"),
    [
        (503, "SERVICE_UNAVAILABLE", 2, None),
        (500, "INTERNAL_ERROR", 2, "unknown"),
        (403, "FORBIDDEN", 1, None),
        (409, "IDEMPOTENCY_KEY_CONFLICT", 1, None),
    ],
)
def test_Cenario25_SemCancelamentoConfirmadoResponde503ENadaMuda(
    integ: IntegrationContext, name: str, status: int, code: str, calls: int, outcome: str | None
) -> None:
    """D22: o 403 de servico nao autorizado tambem e 503, e nao falta de permissao da pessoa."""

    operation = OPERATIONS[name](integ)
    before = operation.state()
    events = len(integ.audit.list_events())
    integ.users.on_cancel = lambda received: _error(status, code)

    response = request(integ, operation, operation.etag)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert operation.state() == before
    bodies = integ.users.cancellations
    assert len(bodies) == calls
    assert len({body["operationKey"] for body in bodies}) == 1
    recorded = integ.audit.list_events()[events:]
    assert [event.metadata["cancellationOutcome"] for event in recorded] == (
        [outcome] if outcome else []
    )
    assert all(event.action is EVENT for event in recorded)


def test_D13_AConfirmacaoQueFalhaResponde500(
    integ: IntegrationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    operation = OPERATIONS["inactivateSector"](integ)

    def inactivate(sector: object, history: Any, before_commit: Any) -> int:
        before_commit()
        raise ConnectionError("detalhe-do-banco")

    monkeypatch.setattr(integ.sectors, "inactivate", inactivate)

    response = request(integ, operation, operation.etag)

    assert response.status_code == 500
    assert response.json() == {
        "success": False,
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Não foi possível concluir a operação. Tente novamente mais tarde.",
            "details": {},
        },
    }
    event = integ.audit.list_events()[-1]
    assert (event.action, event.success) == (EVENT, False)
    assert event.metadata["cancellationOutcome"] == "confirmed"
