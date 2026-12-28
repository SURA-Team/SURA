"""Auditoria do acesso as pastas no log estruturado (SPEC-002, T013; ADR-008; ADR-054, item 10)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime

import pytest

from files_api.domain.access_audit import (
    EXPIRATION_ROUTINE_ACTOR,
    AccessAuditAction,
    AccessAuditCategory,
    AccessAuditEvent,
)
from files_api.infrastructure.audit import (
    StructuredLogAccessAuditLog,
    build_access_audit_log_record,
)

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)

EXCEPTIONAL = {
    AccessAuditAction.INDIVIDUAL_GRANT_CREATED,
    AccessAuditAction.INDIVIDUAL_GRANT_REVOKED,
    AccessAuditAction.INDIVIDUAL_GRANT_EXPIRED,
    AccessAuditAction.EMERGENCY_OPENED,
    AccessAuditAction.EMERGENCY_ENDED,
    AccessAuditAction.EMERGENCY_FILE_ACCESSED,
}


@pytest.mark.parametrize("action", list(AccessAuditAction))
def test_CadaAcaoVaiParaACategoriaDaTabelaDoPlano(action: AccessAuditAction) -> None:
    event = AccessAuditEvent(
        action=action,
        user_id="user-1",
        resource_type="folder",
        resource_id="folder-1",
        occurred_at=NOW,
    )

    expected = (
        AccessAuditCategory.EXCEPTIONAL_FILE_ACCESS
        if action in EXCEPTIONAL
        else AccessAuditCategory.REGISTRATION_CHANGES
    )
    assert build_access_audit_log_record(event, env="local")["category"] == expected.value


def test_ConcessaoIndividualLevaOsCamposDoAdr008EMotivoEValidade() -> None:
    event = AccessAuditEvent(
        action=AccessAuditAction.INDIVIDUAL_GRANT_CREATED,
        user_id="manager-1",
        resource_type="accessGrant",
        resource_id="grant-1",
        occurred_at=NOW,
        correlation_id="corr-1",
        folder_id="folder-1",
        file_id="file-1",
        details={
            "grantedUserId": "user-9",
            "reason": "Auditoria do fechamento",
            "expiresAt": "2026-12-20T12:00:00+00:00",
        },
    )

    record = build_access_audit_log_record(event, env="local")

    assert record["category"] == "exceptional_file_access"
    assert record["action"] == "individual_access_granted"
    assert record["userId"] == "manager-1"
    assert record["resourceType"] == "accessGrant"
    assert record["resourceId"] == "grant-1"
    assert record["result"] == "success"
    assert record["correlationId"] == "corr-1"
    assert record["occurredAt"] == "2026-12-11T12:00:00+00:00"
    assert record["metadata"] == {
        "folderId": "folder-1",
        "fileId": "file-1",
        "grantedUserId": "user-9",
        "reason": "Auditoria do fechamento",
        "expiresAt": "2026-12-20T12:00:00+00:00",
    }


def test_EventoDaRotinaTemARotinaComoUsuario() -> None:
    event = AccessAuditEvent(
        action=AccessAuditAction.EMERGENCY_ENDED,
        user_id=EXPIRATION_ROUTINE_ACTOR,
        resource_type="emergencyAccess",
        resource_id="em-1",
        occurred_at=NOW,
        folder_id="folder-1",
    )

    record = build_access_audit_log_record(event, env="local")

    assert record["userId"] == "files-api:record_access_expirations"
    assert record["category"] == "exceptional_file_access"


def test_EscreveUmaLinhaJsonPorEventoNoLoggerDaAuditoria() -> None:
    lines: list[str] = []

    class Capture(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            lines.append(record.getMessage())

    logger = logging.getLogger("teste.files_api.audit.access")
    logger.handlers.clear()
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(Capture())

    StructuredLogAccessAuditLog(env="local", logger=logger).record(
        AccessAuditEvent(
            action=AccessAuditAction.EMERGENCY_OPENED,
            user_id="admin-1",
            resource_type="emergencyAccess",
            resource_id="em-1",
            occurred_at=NOW,
            details={"reason": "Investigacao"},
        )
    )

    assert len(lines) == 1
    assert json.loads(lines[0])["metadata"]["reason"] == "Investigacao"
