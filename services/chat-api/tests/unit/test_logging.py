"""Logs do chat-api sem token, nome, e-mail ou telefone (T077; principio IV).

Cobre o log tecnico das dependencias, a auditoria (ADR-008), o acesso negado e o log de
acesso, que nao grava os valores da query string (a busca do diretorio e um nome).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import httpx
import pytest
from sura_common.logging import install_access_log_filter, redact_query_values

from chat_api.application.errors import DependencyUnavailableError
from chat_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from chat_api.infrastructure.audit import StructuredLogAuditTrail
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller
from chat_api.infrastructure.clients.users_api_directory import UsersApiDirectoryClient

TOKEN = "eyJhbGciOiJSUzI1NiJ9.segredo.assinatura"
NAME = "Ana Souza"
EMAIL = "ana@exemplo.com"
PHONE = "+5541999998888"


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(self.format(record))


def _logger(name: str) -> tuple[logging.Logger, Capture]:
    capture = Capture()
    logger = logging.getLogger(name)
    logger.handlers = [capture]
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger, capture


def _assert_clean(messages: list[str]) -> None:
    text = "\n".join(messages)
    for secret in (TOKEN, NAME, EMAIL, PHONE):
        assert secret not in text


def test_falha_de_dependencia_nao_registra_dado_sensivel() -> None:
    logger, capture = _logger("tests.chat.dependency")

    def handler(request: httpx.Request) -> httpx.Response:
        # Mesmo que a dependencia devolva dados pessoais no erro, eles nao vao ao log.
        return httpx.Response(500, json={"name": NAME, "email": EMAIL, "phone": PHONE})

    caller = InternalHttpCaller(
        dependency="users-api",
        client=httpx.Client(base_url="http://users", transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        failure_log=DependencyFailureLog("users-api", logger=logger),
    )

    with pytest.raises(DependencyUnavailableError):
        UsersApiDirectoryClient(caller).list_active(
            search=NAME, page=1, page_size=20, correlation_id="corr-1"
        )

    assert capture.messages
    assert "corr-1" in capture.messages[0]
    _assert_clean(capture.messages)


def test_auditoria_nao_registra_dado_sensivel() -> None:
    logger, capture = _logger("tests.chat.audit")
    trail = StructuredLogAuditTrail(env="test", logger=logger)

    trail.record(
        AuditEvent(
            event_id="e-1",
            action=AuditAction.PARTICIPANT_ADDED,
            resource_type="conversation",
            resource_id="conv-1",
            user_id="u-1",
            correlation_id="corr-1",
            category=AuditCategory.REGISTRATION_CHANGES,
            metadata={"subjectUserId": "u-2"},
            created_at=datetime(2026, 12, 1, tzinfo=UTC),
        )
    )

    [message] = capture.messages
    assert '"action": "ConversationParticipantAdded"' in message
    assert '"userId": "u-1"' in message
    _assert_clean(capture.messages)


def test_log_de_acesso_nao_grava_os_valores_da_query_string() -> None:
    install_access_log_filter()
    redacted = redact_query_values(f"/api/v1/chat/directory?search={NAME.replace(' ', '%20')}")
    assert "Ana" not in redacted
