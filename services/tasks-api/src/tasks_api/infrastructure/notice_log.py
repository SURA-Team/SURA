"""Logs dos avisos de tarefa (SPEC-037, D17).

Uma linha JSON por pedido de envio que falhou, um resumo por passagem da rotina do pedido
e um resumo por passagem da rotina de prazo, com as contagens por tipo, a duracao e a
correlacao. Nunca o titulo, a descricao, o nome de ninguem nem o corpo da resposta: so a
chave do evento, o tipo, as tentativas e o codigo do erro.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping

from sura_common.logging import build_log_record

from tasks_api.application.notification_outbox import OutboxFailure, OutboxPassReport
from tasks_api.infrastructure.json_logging import json_stdout_logger

OUTBOX_LOGGER_NAME = "tasks_api.notification_outbox"
DEADLINE_LOGGER_NAME = "tasks_api.deadline_notices"
SERVICE_NAME = "tasks-api"


def log_outbox_report(
    report: OutboxPassReport,
    env: str,
    *,
    correlation_id: str | None = None,
    logger: logging.Logger | None = None,
    summary: bool = True,
) -> None:
    """Registra os pedidos recusados (erro), os que vao repetir (aviso) e o resumo."""

    target = logger or json_stdout_logger(OUTBOX_LOGGER_NAME)
    for failure in report.rejected:
        # 400 ou 403 de um evento so: erro de programacao (D3).
        _log_failure(
            target,
            env,
            correlation_id,
            "ERROR",
            "Pedido de envio recusado pelo Servico de Notificacoes",
            "notification_outbox_rejected",
            failure,
        )
    for failure in report.retried:
        _log_failure(
            target,
            env,
            correlation_id,
            "WARNING",
            "Falha ao publicar pedido de envio; nova tentativa agendada",
            "notification_outbox_retry_scheduled",
            failure,
        )
    if summary:
        _log(
            target,
            env,
            correlation_id,
            "INFO",
            "Passagem do pedido de envio concluida",
            "notification_outbox_pass_finished",
            publishedCount=len(report.published),
            rejectedCount=len(report.rejected),
            retriedCount=len(report.retried),
            discardedCount=len(report.discarded),
            purgedCount=report.purged,
        )


def log_deadline_pass(
    *,
    env: str,
    correlation_id: str | None,
    checked: int,
    sent_by_type: Mapping[str, int],
    skipped_late_by_type: Mapping[str, int],
    duration_ms: int,
    logger: logging.Logger | None = None,
) -> None:
    """Resumo da passagem da rotina de prazo: so contagens (D17)."""

    _log(
        logger or json_stdout_logger(DEADLINE_LOGGER_NAME),
        env,
        correlation_id,
        "INFO",
        "Passagem dos avisos de prazo concluida",
        "tasks_deadline_notices_pass_finished",
        checkedTasks=checked,
        sentByType=dict(sent_by_type),
        skippedLateByType=dict(skipped_late_by_type),
        durationMs=duration_ms,
    )


def log_immediate_failure(
    env: str, correlation_id: str | None, error_type: str, logger: logging.Logger | None = None
) -> None:
    """A publicacao logo depois do commit falhou; o pedido fica para a rotina."""

    _log(
        logger or json_stdout_logger(OUTBOX_LOGGER_NAME),
        env,
        correlation_id,
        "WARNING",
        "Falha na publicacao imediata do aviso; fica para a rotina",
        "notification_outbox_immediate_failed",
        dependency="notifications-api",
        errorType=error_type,
    )


def _log_failure(
    logger: logging.Logger,
    env: str,
    correlation_id: str | None,
    level: str,
    message: str,
    event_type: str,
    failure: OutboxFailure,
) -> None:
    _log(
        logger,
        env,
        correlation_id,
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
    correlation_id: str | None,
    level: str,
    message: str,
    event_type: str,
    **context: object,
) -> None:
    fields: dict[str, object] = dict(context)
    if correlation_id:
        fields["correlationId"] = correlation_id
    record = build_log_record(
        level=level,
        service=SERVICE_NAME,
        env=env,
        message=message,
        eventType=event_type,
        **fields,
    )
    logger.log(logging.getLevelName(level), json.dumps(record, ensure_ascii=False))
