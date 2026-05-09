"""Testes unitarios do servico de auditoria por logging."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from auth_api.infrastructure.security.audit_service import LoggingAuditService


def test_record_logout_logs_structured_audit_event(caplog) -> None:
    caplog.set_level(
        logging.INFO,
        logger="auth_api.infrastructure.security.audit_service",
    )
    occurred_at = datetime(2026, 5, 9, 12, 0, tzinfo=UTC)
    audit_service = LoggingAuditService()

    audit_service.record_logout(
        user_id="user-001",
        session_id="session-001",
        occurred_at=occurred_at,
        metadata={
            "ip_address": "127.0.0.1",
            "user_agent": "pytest",
        },
    )

    assert len(caplog.records) == 1
    record = caplog.records[0]
    assert record.message == "auth.logout"
    assert record.event_type == "AUTH_LOGOUT"
    assert record.user_id == "user-001"
    assert record.session_id == "session-001"
    assert record.occurred_at == occurred_at.isoformat()
    assert record.metadata == {
        "ip_address": "127.0.0.1",
        "user_agent": "pytest",
    }
