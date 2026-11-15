from __future__ import annotations

from datetime import UTC, datetime

from auth_api.domain.audit import (
    AUDIT_EVENT_RESOURCE_TYPES,
    AuditEvent,
    AuditEventType,
    AuditResourceType,
    audit_resource_type,
)


def test_TodoTipoDeEventoTemTipoDeRecurso() -> None:
    # TASK-AUTH-021, criterio 3: um tipo novo no catalogo sem recurso quebra este teste.
    assert set(AUDIT_EVENT_RESOURCE_TYPES) == set(AuditEventType)
    assert audit_resource_type(AuditEventType.LOGIN_FAILED) == AuditResourceType.SESSION
    assert audit_resource_type(AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED) == AuditResourceType.ROUTE


def test_ReprMostraRecursoECorrelacao() -> None:
    event = AuditEvent(
        event_id="audit-002",
        event_type=AuditEventType.SESSION_REVOKED,
        resource_type=AuditResourceType.SESSION,
        resource_id="session-002",
        correlation_id="corr-002",
    )

    assert "session-002" in repr(event)
    assert "corr-002" in repr(event)


def test_AuditEventRegistraDadosEstruturadosSemCredenciais() -> None:
    created_at = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    event = AuditEvent(
        event_id="audit-001",
        event_type=AuditEventType.LOGIN_SUCCEEDED,
        user_id="user-001",
        session_id="session-001",
        reason="ok",
        success=True,
        metadata={"flow": "login"},
        created_at=created_at,
    )

    assert event.event_id == "audit-001"
    assert event.event_type == AuditEventType.LOGIN_SUCCEEDED
    assert event.user_id == "user-001"
    assert event.session_id == "session-001"
    assert event.success is True
    assert event.created_at == created_at
    assert "password" not in repr(event)
    assert "refresh-token-bruto" not in repr(event)


def test_AuditEventReprEStrNaoExpoemMetadataSensivel() -> None:
    event = AuditEvent(
        event_id="audit-sensitive",
        event_type=AuditEventType.LOGIN_FAILED,
        metadata={
            "password": "senha-secreta",
            "RefreshToken": "refresh-token-bruto",
            "token_hash": "hash-sensivel",
        },
    )

    assert "senha-secreta" not in repr(event)
    assert "refresh-token-bruto" not in repr(event)
    assert "hash-sensivel" not in repr(event)
    assert "senha-secreta" not in str(event)
    assert "refresh-token-bruto" not in str(event)
    assert "hash-sensivel" not in str(event)

