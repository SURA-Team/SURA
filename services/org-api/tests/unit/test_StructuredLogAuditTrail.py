"""Trilha de auditoria em log estruturado (ADR-008 e ADR-029)."""

from __future__ import annotations

import io
import json
import logging
from datetime import UTC, datetime

import pytest

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.infrastructure.audit import (
    AUDIT_LOGGER_NAME,
    StructuredLogAuditTrail,
    build_audit_log_record,
)

NOW = datetime(2026, 10, 8, 12, 0, tzinfo=UTC)


def _event(**overrides: object) -> AuditEvent:
    values: dict[str, object] = {
        "event_id": "audit-1",
        "action": AuditAction.PROPERTY_UPDATED,
        "resource_type": "property",
        "resource_id": "property-1",
        "user_id": "user-1",
        "correlation_id": "corr-1",
        "created_at": NOW,
    }
    values.update(overrides)
    return AuditEvent(**values)  # type: ignore[arg-type]


def test_RegistroTrazOsCamposExigidosPeloAdr008EmCamelCase() -> None:
    record = build_audit_log_record(_event(), env="local")

    assert {key: record[key] for key in record if key != "timestamp"} == {
        "level": "INFO",
        "service": "org-api",
        "env": "local",
        "message": "Evento de auditoria",
        "eventType": "audit",
        "auditEventId": "audit-1",
        "category": "registration_changes",
        "action": "PropertyUpdated",
        "resourceType": "property",
        "resourceId": "property-1",
        "userId": "user-1",
        "result": "success",
        "correlationId": "corr-1",
        "occurredAt": "2026-10-08T12:00:00+00:00",
    }


def test_RegistroOmiteCamposAusentes() -> None:
    record = build_audit_log_record(_event(user_id=None, correlation_id=None), env="local")

    assert "userId" not in record
    assert "correlationId" not in record


def test_RecordEscreveUmaLinhaJsonPorEvento() -> None:
    stream = io.StringIO()
    logger = logging.getLogger(f"{AUDIT_LOGGER_NAME}.teste")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    trail = StructuredLogAuditTrail(env="test", logger=logger)

    trail.record(_event(action=AuditAction.PROPERTY_CREATED))
    trail.record(_event(action=AuditAction.PROPERTY_INACTIVATED))

    lines = stream.getvalue().splitlines()
    assert [json.loads(line)["action"] for line in lines] == [
        "PropertyCreated",
        "PropertyInactivated",
    ]


def test_LoggerPadraoEscreveNaSaidaMesmoComORaizEmWarning(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # O handler padrao guarda a saida do momento em que e criado; o teste parte de um
    # logger sem handler, para que ele seja criado sobre a saida capturada.
    monkeypatch.setattr(logging.getLogger(AUDIT_LOGGER_NAME), "handlers", [])
    monkeypatch.setattr(logging.getLogger(), "level", logging.WARNING)
    trail = StructuredLogAuditTrail(env="local")

    trail.record(_event())

    out = capsys.readouterr().out
    assert json.loads(out.strip().splitlines()[-1])["resourceId"] == "property-1"


def test_EventosDosResponsaveisDoSetorTrazemSoIdentificadores() -> None:
    """SPEC-009, T017: os eventos da troca e do encerramento nao trazem nome, e-mail,
    telefone nem CPF (research D10)."""

    from org_api.domain.property_sector_managers import (
        ENDED_USER_TRANSFERRED,
        SectorManagersChange,
        sector_managers_audit_metadata,
    )

    change = SectorManagersChange(("user-3",), ("user-1",), "user-1", "user-3")
    events = [
        _event(
            action=AuditAction.PROPERTY_SECTOR_MANAGERS_REPLACED,
            resource_type="propertySector",
            metadata=sector_managers_audit_metadata("property-1", "sector-a", change, 4),
        ),
        _event(
            action=AuditAction.PROPERTY_SECTOR_MANAGERS_ENDED,
            resource_type="propertySector",
            metadata=sector_managers_audit_metadata(
                "property-1", "sector-a", change, 5, ENDED_USER_TRANSFERRED, "transfer-9"
            ),
        ),
    ]

    for event in events:
        record = build_audit_log_record(event, env="test")
        text = json.dumps(record, ensure_ascii=False).lower()
        assert record["action"] in ("PropertySectorManagersReplaced", "PropertySectorManagersEnded")
        for forbidden in ("name", "email", "e-mail", "phone", "telefone", "cpf"):
            assert forbidden not in text

    assert events[1].metadata == {
        "propertyId": "property-1",
        "sectorId": "sector-a",
        "addedUserIds": ["user-3"],
        "removedUserIds": ["user-1"],
        "previousPrimaryUserId": "user-1",
        "newPrimaryUserId": "user-3",
        "version": 5,
        "reason": "userTransferred",
        "operationId": "transfer-9",
    }
