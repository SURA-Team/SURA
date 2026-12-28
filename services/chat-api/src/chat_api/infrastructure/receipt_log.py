"""Log tecnico dos recibos de entrega e leitura, em JSON, com o identificador de correlacao.

SPEC-025, pesquisa R14: `chat_receipts_recorded` (conversa, origem e quantidade de
mensagens) e `chat_receipts_failed` (origem e tipo do erro). Nunca recebe o texto das
mensagens nem identificador de conexao.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

RECEIPTS_LOGGER_NAME = "chat_api.receipts"
SERVICE_NAME = "chat-api"
RECORDED_EVENT = "chat_receipts_recorded"
FAILED_EVENT = "chat_receipts_failed"


class ReceiptLog:
    """`ReceiptLogPort` que escreve uma linha JSON por evento."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(RECEIPTS_LOGGER_NAME)

    def recorded(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        origin: str,
        messages: int,
    ) -> None:
        self._write(
            "INFO",
            "Recibos de entrega e leitura gravados",
            RECORDED_EVENT,
            correlation_id,
            {"conversationId": conversation_id, "origin": origin, "messages": messages},
        )

    def failed(
        self,
        *,
        correlation_id: str | None,
        origin: str,
        error_type: str,
        conversation_id: str | None = None,
    ) -> None:
        fields: dict[str, object] = {"origin": origin, "errorType": error_type}
        if conversation_id is not None:
            fields["conversationId"] = conversation_id
        self._write(
            "WARNING",
            "Recibos de entrega e leitura nao gravados",
            FAILED_EVENT,
            correlation_id,
            fields,
        )

    def _write(
        self,
        level: str,
        message: str,
        event_type: str,
        correlation_id: str | None,
        fields: dict[str, object],
    ) -> None:
        record = build_log_record(
            level=level,
            service=SERVICE_NAME,
            env=self._env,
            message=message,
            eventType=event_type,
            correlationId=correlation_id,
            **fields,
        )
        line = json.dumps(record, ensure_ascii=False)
        if level == "WARNING":
            self._logger.warning(line)
        else:
            self._logger.info(line)
