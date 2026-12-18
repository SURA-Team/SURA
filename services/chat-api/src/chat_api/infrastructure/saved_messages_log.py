"""Log tecnico das mensagens fixadas e salvas (SPEC-034), em JSON, com a correlacao.

Leva a acao e os identificadores; nunca o texto da mensagem nem o nome de uma categoria
(pesquisa da SPEC-034, R12; constituicao, principio IV).
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

SAVED_MESSAGES_LOGGER_NAME = "chat_api.saved_messages"
SERVICE_NAME = "chat-api"


class SavedMessagesLog:
    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(SAVED_MESSAGES_LOGGER_NAME)

    def pinned_messages_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
        changed: bool,
    ) -> None:
        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Fixadas da conversa",
            eventType="chat_pinned_messages",
            correlationId=correlation_id,
            action=action,
            conversationId=conversation_id,
            messageId=message_id,
            changed=changed,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))

    def saved_message_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
    ) -> None:
        """Favoritar, desfavoritar e categorizar: so a acao e os identificadores."""

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Marcacao pessoal da mensagem",
            eventType="chat_saved_message",
            correlationId=correlation_id,
            action=action,
            conversationId=conversation_id,
            messageId=message_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))

    def message_category_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        category_id: str,
    ) -> None:
        """Criar, renomear e excluir uma categoria (historia 3): nunca o nome dela."""

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Categoria pessoal",
            eventType="chat_message_category",
            correlationId=correlation_id,
            action=action,
            categoryId=category_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
