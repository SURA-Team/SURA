from __future__ import annotations

import io
import json
from datetime import UTC, datetime

import pytest

from auth_api.domain.audit import AuditEvent, AuditEventType, AuditResourceType
from auth_api.infrastructure.repositories import StdoutAuditRepository


def _record_events(*events: AuditEvent) -> list[str]:
    stream = io.StringIO()
    repository = StdoutAuditRepository(env="test", stream=stream)

    for event in events:
        repository.record(event)

    repository.close()
    return stream.getvalue().splitlines()


def test_StdoutAuditRepositoryEmiteUmaLinhaJsonIdentificadaComoAuditoria() -> None:
    lines = _record_events(
        AuditEvent(
            event_id="evento-1",
            event_type=AuditEventType.LOGIN_SUCCEEDED,
            created_at=datetime(2026, 10, 16, 12, 0, tzinfo=UTC),
            user_id="usuario-1",
            session_id="sessao-1",
            success=True,
            metadata={"ip": "127.0.0.1"},
            resource_type=AuditResourceType.SESSION,
            resource_id="sessao-1",
            correlation_id="corr-1",
            ip_address="203.0.113.7",
        )
    )

    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["eventType"] == "audit"
    assert record["service"] == "auth-api"
    assert record["env"] == "test"
    assert record["level"] == "INFO"
    assert record["audit"] == {
        "eventId": "evento-1",
        "eventType": "loginSucceeded",
        "category": "security",
        "createdAt": "2026-10-16T12:00:00+00:00",
        "userId": "usuario-1",
        "sessionId": "sessao-1",
        "refreshTokenId": None,
        "reason": None,
        "success": True,
        "resourceType": "session",
        "resourceId": "sessao-1",
        "correlationId": "corr-1",
        "ipAddress": "203.0.113.7",
        "metadata": {"ip": "127.0.0.1"},
    }


def test_StdoutAuditRepositoryRejeitaTipoRemovidoDoCatalogo() -> None:
    stream = io.StringIO()
    repository = StdoutAuditRepository(env="test", stream=stream)

    for tipo in ("SessionActivityConfirmed", "SessionActivityConfirmationRequested"):
        with pytest.raises(ValueError):
            repository.record(AuditEvent(event_id="audit-removido", event_type=tipo))

    repository.close()
    assert stream.getvalue() == ""


def test_StdoutAuditRepositoryEscreveEventoRecebidoDepoisDoClose() -> None:
    stream = io.StringIO()
    repository = StdoutAuditRepository(env="test", stream=stream)

    repository.close()
    repository.record(AuditEvent(event_id="evento-tardio", event_type=AuditEventType.LOGIN_FAILED))

    lines = stream.getvalue().splitlines()
    assert [json.loads(line)["audit"]["eventId"] for line in lines] == ["evento-tardio"]


def test_StdoutAuditRepositoryEmiteUmaLinhaPorEvento() -> None:
    lines = _record_events(
        AuditEvent(event_id="evento-1", event_type=AuditEventType.LOGIN_FAILED),
        AuditEvent(event_id="evento-2", event_type=AuditEventType.LOGOUT_SUCCEEDED),
    )

    assert [json.loads(line)["audit"]["eventId"] for line in lines] == ["evento-1", "evento-2"]


def test_StdoutAuditRepositoryNaoEmiteSenhaTokenCodigoDeRecuperacaoNemResetToken() -> None:
    segredos = {
        "password": "senha-secreta",
        "token": "token-bruto-secreto",
        "accessToken": "access-token-secreto",
        "refresh_token": "refresh-token-secreto",
        "recoveryCode": "codigo-de-recuperacao-secreto",
        "resetToken": "reset-token-secreto",
    }
    lines = _record_events(
        AuditEvent(
            event_id="evento-1",
            event_type=AuditEventType.PASSWORD_RESET_SUCCEEDED,
            metadata={
                **segredos,
                "canal": "email",
                "detalhes": {"reset_token": "reset-token-aninhado-secreto", "tentativa": 1},
            },
        )
    )

    saida = "\n".join(lines)
    for valor in [*segredos.values(), "reset-token-aninhado-secreto"]:
        assert valor not in saida

    metadata = json.loads(lines[0])["audit"]["metadata"]
    assert metadata == {"canal": "email", "detalhes": {"tentativa": 1}}


def test_StdoutAuditRepositoryCloseEIdempotente() -> None:
    repository = StdoutAuditRepository(env="test", stream=io.StringIO())

    repository.close()
    repository.close()
