"""Log do pedido de envio de avisos (SPEC-040, D3).

Uma linha JSON por pedido que falhou e um resumo. Sem dado pessoal: so a chave do
evento, o tipo, as tentativas e o codigo do erro, nunca os `params`.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from users_api.application.notification_outbox import OutboxFailure, OutboxPassReport
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    _json_stdout_logger,
)

LOGGER_NAME = "users_api.notification_outbox"
SERVICE_NAME = "users-api"


def log_outbox_report(
    report: OutboxPassReport,
    env: str,
    logger: logging.Logger | None = None,
    *,
    summary: bool = True,
) -> None:
    """Registra os pedidos recusados (erro), os que vao repetir (aviso) e o resumo."""

    target = logger or _json_stdout_logger(LOGGER_NAME)

    for failure in report.rejected:
        # 400 ou 403 de um evento so: erro de programacao (D3).
        _log_failure(
            target,
            env,
            "ERROR",
            "Pedido de envio recusado pelo Servico de Notificacoes",
            "notification_outbox_rejected",
            failure,
        )
    for failure in report.retried:
        _log_failure(
            target,
            env,
            "WARNING",
            "Falha ao publicar pedido de envio; nova tentativa agendada",
            "notification_outbox_retry_scheduled",
            failure,
        )

    if summary:
        _log(
            target,
            env,
            "INFO",
            "Passagem do pedido de envio concluida",
            "notification_outbox_pass_finished",
            publishedCount=len(report.published),
            rejectedCount=len(report.rejected),
            retriedCount=len(report.retried),
            purgedCount=report.purged,
        )


def _log_failure(
    logger: logging.Logger,
    env: str,
    level: str,
    message: str,
    event_type: str,
    failure: OutboxFailure,
) -> None:
    _log(
        logger,
        env,
        level,
        message,
        event_type,
        dependency="notifications-api",
        eventKey=failure.event_key,
        notificationType=failure.event_type,
        attempts=failure.attempts,
        errorCode=failure.error_code,
        statusCode=failure.status_code,
        nextAttemptAt=failure.next_attempt_at.isoformat(),
    )


def _log(
    logger: logging.Logger,
    env: str,
    level: str,
    message: str,
    event_type: str,
    **context: object,
) -> None:
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=env,
        message=message,
        eventType=event_type,
        **context,
    )
    logger.log(logging.getLevelName(level), json.dumps(record, ensure_ascii=False))
