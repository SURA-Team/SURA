"""Log tecnico da conexao em tempo real, em JSON, com o identificador de correlacao.

Nunca recebe o texto das mensagens, o ticket, o access token nem um identificador de
conexao completo (constituicao, principio IV; plano da SPEC-024, principio V): a conexao
aparece so pelos 8 primeiros caracteres.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record
from sura_common.logging.access_log import redact_query_values

from chat_api.infrastructure.json_logging import json_stdout_logger

REALTIME_LOGGER_NAME = "chat_api.realtime"
# O uvicorn registra a abertura do WebSocket neste logger, com a query string.
UVICORN_ERROR_LOGGER_NAME = "uvicorn.error"
WEBSOCKET_LOG_PREFIX = '%s - "WebSocket %s"'
SERVICE_NAME = "chat-api"
CONNECTION_ID_PREFIX = 8


def short_connection_id(connection_id: str) -> str:
    return connection_id[:CONNECTION_ID_PREFIX]


class WebSocketTicketRedactingFilter(logging.Filter):
    """Troca o valor do `ticket` no caminho que o uvicorn registra na abertura do WebSocket.

    O log de acesso do HTTP ja passa pelo filtro do `sura_common`; a linha do WebSocket
    sai no logger `uvicorn.error`, no formato `(client_addr, path_com_query)`.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        if (
            isinstance(record.msg, str)
            and record.msg.startswith(WEBSOCKET_LOG_PREFIX)
            and isinstance(record.args, tuple)
            and len(record.args) >= 2
        ):
            args = list(record.args)
            args[1] = redact_query_values(str(args[1]))
            record.args = tuple(args)
        return True


def install_websocket_log_filter() -> None:
    """Instala o filtro no logger do uvicorn, uma vez so."""

    logger = logging.getLogger(UVICORN_ERROR_LOGGER_NAME)
    if not any(isinstance(item, WebSocketTicketRedactingFilter) for item in logger.filters):
        logger.addFilter(WebSocketTicketRedactingFilter())


class RealtimeLog:
    """Eventos tecnicos da conexao em tempo real, da distribuicao e da escuta."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(REALTIME_LOGGER_NAME)

    def fanout(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        connections: int,
        failures: int,
        notice_type: str | None = None,
    ) -> None:
        # O tipo do aviso so vai quando nao e o `message` da SPEC-024 (SPEC-031, R8).
        extra = {"noticeType": notice_type} if notice_type is not None else {}
        self._write(
            "INFO",
            "Distribuicao de mensagem em tempo real",
            eventType="chat_realtime_fanout",
            correlationId=correlation_id,
            conversationId=conversation_id,
            connections=connections,
            failures=failures,
            **extra,
        )

    def receipts_fanout(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        connections: int,
        failures: int,
    ) -> None:
        """Distribuicao do `receipt.updated` (SPEC-025, pesquisa R14), so com quantidades."""

        self._write(
            "INFO",
            "Distribuicao de recibo em tempo real",
            eventType="chat_realtime_receipts_fanout",
            correlationId=correlation_id,
            conversationId=conversation_id,
            connections=connections,
            failures=failures,
        )

    def fanout_skipped(
        self, *, correlation_id: str | None, conversation_id: str, reason: str
    ) -> None:
        self._write(
            "WARNING",
            "Distribuicao de mensagem em tempo real nao feita",
            eventType="chat_realtime_fanout",
            correlationId=correlation_id,
            conversationId=conversation_id,
            reason=reason,
        )

    def connection_opened(self, *, correlation_id: str | None, connection_id: str) -> None:
        self._write(
            "INFO",
            "Conexao em tempo real aberta",
            eventType="chat_realtime_connection_opened",
            correlationId=correlation_id,
            connection=short_connection_id(connection_id),
        )

    def connection_refused(self, *, correlation_id: str | None, reason: str) -> None:
        self._write(
            "INFO",
            "Conexao em tempo real recusada",
            eventType="chat_realtime_connection_refused",
            correlationId=correlation_id,
            reason=reason,
        )

    def connection_closed(
        self, *, correlation_id: str | None, connection_id: str, reason: str
    ) -> None:
        self._write(
            "INFO",
            "Conexao em tempo real fechada",
            eventType="chat_realtime_connection_closed",
            correlationId=correlation_id,
            connection=short_connection_id(connection_id),
            reason=reason,
        )

    def listener_failure(self, *, error_type: str, retry_in_seconds: float) -> None:
        self._write(
            "WARNING",
            "Escuta do aviso entre instancias caiu; nova tentativa",
            eventType="chat_realtime_listener_failure",
            errorType=error_type,
            retryInSeconds=retry_in_seconds,
        )

    def notice_failure(
        self, *, correlation_id: str | None, notice_type: str | None, error_type: str
    ) -> None:
        self._write(
            "ERROR",
            "Falha ao tratar aviso entre instancias",
            eventType="chat_realtime_notice_failure",
            correlationId=correlation_id,
            noticeType=notice_type,
            errorType=error_type,
        )

    def close_user_failure(self, *, correlation_id: str | None, error_type: str) -> None:
        self._write(
            "ERROR",
            "Falha ao avisar o fechamento das conexoes do colaborador",
            eventType="chat_realtime_close_user_failure",
            correlationId=correlation_id,
            errorType=error_type,
        )

    # Presenca (SPEC-027, pesquisa R9): so quantidades e a correlacao, nunca o colaborador
    # nem a hora em que ele entrou ou saiu, para o log nao virar "visto por ultimo".

    def presence_subscribed(self, *, correlation_id: str | None, users: int) -> None:
        self._write(
            "INFO",
            "Assinatura de presenca",
            eventType="chat_presence_subscribed",
            correlationId=correlation_id,
            users=users,
        )

    def presence_delivered(
        self, *, correlation_id: str | None, connections: int, failures: int
    ) -> None:
        self._write(
            "INFO",
            "Entrega de presenca",
            eventType="chat_presence_delivered",
            correlationId=correlation_id,
            connections=connections,
            failures=failures,
        )

    def presence_swept(self, *, removed_users: int) -> None:
        self._write(
            "INFO",
            "Varredura de presenca",
            eventType="chat_presence_swept",
            users=removed_users,
        )

    def presence_failure(self, *, step: str, error_type: str) -> None:
        self._write(
            "WARNING",
            "Falha na presenca",
            eventType="chat_presence_failure",
            step=step,
            errorType=error_type,
        )

    def _write(self, level: str, message: str, **context: object) -> None:
        record = build_log_record(
            level=level, service=SERVICE_NAME, env=self._env, message=message, **context
        )
        self._logger.log(
            logging.getLevelName(level), json.dumps(record, ensure_ascii=False)
        )
