"""Log das acoes de Solicitacoes e do perfil restrito, em JSON, com a correlacao.

Nunca recebe o texto das mensagens (constituicao, principio V; pesquisa da SPEC-023,
R12): so os identificadores da conversa e de quem age. As acoes nao entram no
historico funcional da conversa, porque quem enviou nao e avisado (DEC-015 q3).
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

REQUEST_LOGGER_NAME = "chat_api.requests"
SERVICE_NAME = "chat-api"


class RequestLog:
    """Implementa a porta `RequestEventLog` de `conversation_request_service`."""

    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(REQUEST_LOGGER_NAME)

    def event(
        self,
        event_type: str,
        *,
        correlation_id: str | None,
        conversation_id: str,
        user_id: str,
    ) -> None:
        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Acao de Solicitacoes do Chat",
            eventType=event_type,
            correlationId=correlation_id,
            conversationId=conversation_id,
            userId=user_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
