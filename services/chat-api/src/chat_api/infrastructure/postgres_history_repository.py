"""Repositorio PostgreSQL de `conversation_history` (ADR-029): so inclusao e leitura.

Nao ha metodo de alteracao nem de exclusao; o banco tambem os recusa (migracao 0001).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from chat_api.domain.history import HistoryAction, HistoryEntry, HistoryReason
from chat_api.infrastructure.database.models import ConversationHistoryModel


class PostgresHistoryRepository:
    """Grava os itens do historico na sessao recebida, na transacao da alteracao."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def append(self, conversation_id: str, entry: HistoryEntry) -> str:
        entry_id = uuid.uuid4()
        self._session.add(
            ConversationHistoryModel(
                id=entry_id,
                conversation_id=uuid.UUID(conversation_id),
                action=entry.action.value,
                actor_user_id=entry.actor_user_id,
                subject_user_id=entry.subject_user_id,
                reason=entry.reason.value if entry.reason is not None else None,
                occurred_at=entry.occurred_at,
                correlation_id=entry.correlation_id,
            )
        )
        self._session.flush()
        return str(entry_id)

    def list_for_conversation(self, conversation_id: str) -> Sequence[HistoryEntry]:
        """Todos os itens da conversa, do mais recente para o mais antigo.

        O recorte pelos periodos de quem consulta (DEC-017 q3) e a paginacao ficam com as
        consultas da historia 3.
        """

        rows = self._session.execute(
            select(ConversationHistoryModel)
            .where(ConversationHistoryModel.conversation_id == uuid.UUID(conversation_id))
            .order_by(
                ConversationHistoryModel.occurred_at.desc(),
                ConversationHistoryModel.id.desc(),
            )
        ).scalars()
        return [
            HistoryEntry(
                action=HistoryAction(row.action),
                occurred_at=row.occurred_at,
                actor_user_id=row.actor_user_id,
                subject_user_id=row.subject_user_id,
                reason=HistoryReason(row.reason) if row.reason is not None else None,
                correlation_id=row.correlation_id,
            )
            for row in rows
        ]
