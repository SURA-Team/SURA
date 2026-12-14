"""Repositorio PostgreSQL de `conversation_history` (ADR-029): so inclusao e leitura.

Nao ha metodo de alteracao nem de exclusao; o banco tambem os recusa (migracao 0001).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import and_, or_, select, true
from sqlalchemy.orm import Session

from chat_api.domain.history import HistoryAction, HistoryEntry, HistoryReason
from chat_api.infrastructure.database.models import ConversationHistoryModel


@dataclass(frozen=True, slots=True)
class StoredHistoryEntry:
    """Item gravado, com o identificador usado no cursor e na resposta."""

    id: str
    entry: HistoryEntry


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
                target_property_id=entry.target_property_id,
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
            _to_entry(row)
            for row in rows
        ]

    def list_page(
        self,
        conversation_id: str,
        periods: Sequence[tuple[datetime, datetime | None]],
        after: tuple[datetime, str] | None,
        limit: int,
    ) -> list[StoredHistoryEntry]:
        """Itens dentro dos periodos informados, do mais recente; `after` e o cursor.

        Quem consulta ve so o que aconteceu enquanto participava (DEC-017 q3). A excecao e
        `propertyInactivated`, que vai a quem tem qualquer periodo no canal (SPEC-026,
        pesquisa R4): quem chama ja conferiu que `periods` nao esta vazio.
        """

        if not periods:
            return []
        model = ConversationHistoryModel
        within = or_(
            *(
                and_(
                    model.occurred_at >= start,
                    true() if end is None else model.occurred_at <= end,
                )
                for start, end in periods
            )
        )
        statement = select(model).where(
            model.conversation_id == uuid.UUID(conversation_id),
            or_(within, model.action == HistoryAction.PROPERTY_INACTIVATED.value),
        )
        if after is not None:
            after_at, after_id = after
            try:
                after_uuid = uuid.UUID(after_id)
            except ValueError:
                return []
            statement = statement.where(
                or_(
                    model.occurred_at < after_at,
                    and_(model.occurred_at == after_at, model.id < after_uuid),
                )
            )
        rows = self._session.execute(
            statement.order_by(model.occurred_at.desc(), model.id.desc()).limit(limit)
        ).scalars()
        return [
            StoredHistoryEntry(
                id=str(row.id),
                entry=_to_entry(row),
            )
            for row in rows
        ]


def _to_entry(row: ConversationHistoryModel) -> HistoryEntry:
    return HistoryEntry(
        action=HistoryAction(row.action),
        occurred_at=row.occurred_at,
        actor_user_id=row.actor_user_id,
        subject_user_id=row.subject_user_id,
        reason=HistoryReason(row.reason) if row.reason is not None else None,
        correlation_id=row.correlation_id,
        target_property_id=row.target_property_id,
    )
