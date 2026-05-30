from __future__ import annotations

from datetime import UTC, datetime

from auth_api.domain.audit import AuditEvent, AuditEventType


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

