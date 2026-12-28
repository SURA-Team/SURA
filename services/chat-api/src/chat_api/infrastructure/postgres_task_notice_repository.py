"""Avisos de tarefa criada no PostgreSQL (SPEC-030, T075; `task_notices`, pesquisa R7).

Um aviso por tarefa e conversa. A gravacao acontece na transacao da mensagem, sob a trava
da conversa; o `ON CONFLICT` cobre a corrida que a trava ja impede.
"""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from chat_api.infrastructure.database.models import TaskNoticeModel


class PostgresTaskNoticeRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_message_id(self, conversation_id: str, task_id: str) -> str | None:
        try:
            conversation_uuid = uuid.UUID(conversation_id)
        except ValueError:
            return None
        message_id = self._session.execute(
            select(TaskNoticeModel.message_id).where(
                TaskNoticeModel.conversation_id == conversation_uuid,
                TaskNoticeModel.task_id == task_id,
            )
        ).scalar_one_or_none()
        return str(message_id) if message_id is not None else None

    def add(self, conversation_id: str, task_id: str, message_id: str) -> None:
        self._session.execute(
            insert(TaskNoticeModel)
            .values(
                conversation_id=uuid.UUID(conversation_id),
                task_id=task_id,
                message_id=uuid.UUID(message_id),
                created_at=func.clock_timestamp(),
            )
            .on_conflict_do_nothing()
        )
