"""Log do pedido de envio dos avisos do Chat (SPEC-028, pesquisa R4; padrão da SPEC-040).

Uma linha JSON por pedido que falhou e um resumo. Sem dado pessoal nem texto: só a chave
do evento, o tipo, as tentativas e o código do erro, nunca os `params` nem o nome da
conversa.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.application.notification_publisher import OutboxFailure, OutboxPassReport
from chat_api.infrastructure.json_logging import json_stdout_logger

LOGGER_NAME = "chat_api.notification_outbox"
SERVICE_NAME = "chat-api"
DEPENDENCY = "notifications-api"


class NotificationOutboxLogger:
    """Implementa a porta `NotificationOutboxLog`."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(LOGGER_NAME)

    def report(self, report: object, *, summary: bool = True) -> None:
        """Os pedidos recusados (erro), os que vão repetir (aviso) e, na rotina, o resumo."""

        assert isinstance(report, OutboxPassReport)
        for failure in report.rejected:
            # 400 ou 403 de um evento só: erro de programação.
            self._failure(
                "ERROR",
                "Pedido de envio recusado pelo Servico de Notificacoes",
                "notification_outbox_rejected",
                failure,
            )
        for failure in report.retried:
            self._failure(
                "WARNING",
                "Falha ao publicar pedido de envio; nova tentativa agendada",
                "notification_outbox_retry_scheduled",
                failure,
            )
        if summary:
            self._log(
                "INFO",
                "Passagem do pedido de envio concluida",
                "notification_outbox_pass_finished",
                publishedCount=len(report.published),
                rejectedCount=len(report.rejected),
                retriedCount=len(report.retried),
                purgedCount=report.purged,
            )

    def immediate_failed(self, error_type: str, correlation_id: str | None) -> None:
        self._log(
            "WARNING",
            "Falha na publicacao imediata do aviso; fica para a rotina",
            "notification_outbox_immediate_failed",
            dependency=DEPENDENCY,
            errorType=error_type,
            correlationId=correlation_id,
        )

    def _failure(self, level: str, message: str, event_type: str, failure: OutboxFailure) -> None:
        self._log(
            level,
            message,
            event_type,
            dependency=DEPENDENCY,
            eventKey=failure.event_key,
            notificationType=failure.event_type,
            attempts=failure.attempts,
            errorCode=failure.error_code,
            statusCode=failure.status_code,
            nextAttemptAt=failure.next_attempt_at.isoformat(),
        )

    def _log(self, level: str, message: str, event_type: str, **context: object) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=self._env,
            message=message,
            eventType=event_type,
            **context,
        )
        self._logger.log(logging.getLevelName(level), json.dumps(record, ensure_ascii=False))
