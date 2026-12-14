"""Repositorio PostgreSQL de `task_history` (ADR-029 e D12): so inclusao e leitura.

Nao ha metodo de alteracao nem de exclusao; o papel do servico tambem nao tem essas
permissoes no banco (migracao `tar001a`).
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from tasks_api.domain.history import (
    ActorType,
    HistoryAction,
    HistoryEntry,
    HistoryReason,
)
from tasks_api.infrastructure.database.models import TaskHistoryModel


class PostgresHistoryRepository:
    """Grava os itens do historico na sessao recebida, na transacao da alteracao."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, entry: HistoryEntry) -> None:
        self._session.add(
            TaskHistoryModel(
                id=uuid.uuid4(),
                task_id=uuid.UUID(entry.task_id),
                action=entry.action.value,
                actor_type=entry.actor_type.value,
                actor_id=entry.actor_id,
                occurred_at=entry.occurred_at,
                changes=list(entry.changes),
                reason=entry.reason.value if entry.reason is not None else None,
                correlation_id=entry.correlation_id,
            )
        )
        self._session.flush()

    def list_for_task(self, task_id: str) -> list[HistoryEntry]:
        rows = self._session.execute(
            select(TaskHistoryModel)
            .where(TaskHistoryModel.task_id == uuid.UUID(task_id))
            .order_by(TaskHistoryModel.occurred_at, TaskHistoryModel.id)
        ).scalars()
        return [
            HistoryEntry(
                task_id=str(row.task_id),
                action=HistoryAction(row.action),
                actor_type=ActorType(row.actor_type),
                actor_id=row.actor_id,
                occurred_at=row.occurred_at,
                changes=tuple(row.changes),
                reason=HistoryReason(row.reason) if row.reason is not None else None,
                correlation_id=row.correlation_id,
            )
            for row in rows
        ]
