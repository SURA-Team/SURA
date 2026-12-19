"""Log tecnico das interacoes da SPEC-030 (reacoes, mencoes, threads e avisos de tarefa),
em JSON, com a correlacao (pesquisa R10; constituicao, principio V).

Leva a acao e os identificadores; nunca o texto da mensagem, o excerto, o emoji nem o
titulo da tarefa. Reagir, mencionar, responder e avisar tarefa nao sao eventos do ADR-008.
"""

from __future__ import annotations

import json
import logging

from sura_common.logging import build_log_record

from chat_api.infrastructure.json_logging import json_stdout_logger

INTERACTION_LOGGER_NAME = "chat_api.interactions"
SERVICE_NAME = "chat-api"


class InteractionLog:
    def __init__(self, env: str = "local", logger: logging.Logger | None = None) -> None:
        self._env = env
        self._logger = logger or json_stdout_logger(INTERACTION_LOGGER_NAME)

    def reaction_changed(
        self,
        *,
        correlation_id: str | None,
        action: str,
        conversation_id: str,
        message_id: str,
    ) -> None:
        """`chat_reaction`: `set`, `change`, `remove` ou `unchanged`, sem o emoji."""

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Reacao a mensagem",
            eventType="chat_reaction",
            correlationId=correlation_id,
            action=action,
            conversationId=conversation_id,
            messageId=message_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))

    def mention_refused(
        self,
        *,
        correlation_id: str | None,
        reason: str,
        conversation_id: str,
    ) -> None:
        """`chat_mention_check`, so na recusa: o motivo, sem o texto nem quem foi
        mencionado."""

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Mencao recusada",
            eventType="chat_mention_check",
            correlationId=correlation_id,
            reason=reason,
            conversationId=conversation_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))

    def task_notice(
        self,
        *,
        correlation_id: str | None,
        outcome: str,
        conversation_id: str,
        task_id: str,
        message_id: str | None = None,
    ) -> None:
        """`chat_task_notice`: `published`, `repeated` ou `refused`, sem o titulo."""

        record = build_log_record(
            level="INFO",
            service=SERVICE_NAME,
            env=self._env,
            message="Aviso de tarefa criada",
            eventType="chat_task_notice",
            correlationId=correlation_id,
            outcome=outcome,
            conversationId=conversation_id,
            taskId=task_id,
            messageId=message_id,
        )
        self._logger.info(json.dumps(record, ensure_ascii=False))
