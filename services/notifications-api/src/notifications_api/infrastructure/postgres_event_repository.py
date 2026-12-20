"""Repositorio PostgreSQL dos eventos publicados (`notification_events`; D3 e D4)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, exists, null, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from notifications_api.application.ports.repositories import NewEvent, PendingEvent
from notifications_api.infrastructure.database.models import (
    NotificationEventModel,
    NotificationModel,
)

UNIQUE_MODULE_KEY = "uq_notification_events_module_key"


class PostgresEventRepository:
    """Gravacao sem repetir, reserva com `FOR UPDATE SKIP LOCKED`, devolucao e conclusao."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: NewEvent, received_at: datetime) -> uuid.UUID | None:
        # `ON CONFLICT DO NOTHING`: o pedido igual que chega ao mesmo tempo espera o commit
        # do primeiro e nao grava nada; a resposta dele e `duplicate`.
        statement = (
            insert(NotificationEventModel)
            .values(
                id=uuid.uuid4(),
                module=event.module,
                event_key=event.event_key,
                type=event.type,
                occurred_at=event.occurred_at,
                payload=dict(event.payload),
                attempts=0,
                next_attempt_at=received_at,
                received_at=received_at,
            )
            .on_conflict_do_nothing(constraint=UNIQUE_MODULE_KEY)
            .returning(NotificationEventModel.id)
        )
        return self._session.execute(statement).scalar_one_or_none()

    def reserve(
        self,
        now: datetime,
        lease_until: datetime,
        limit: int,
        event_ids: Sequence[uuid.UUID] | None = None,
    ) -> list[PendingEvent]:
        query = (
            select(NotificationEventModel)
            .where(
                NotificationEventModel.processed_at.is_(None),
                NotificationEventModel.next_attempt_at <= now,
            )
            .order_by(NotificationEventModel.next_attempt_at, NotificationEventModel.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        if event_ids is not None:
            if not event_ids:
                return []
            query = query.where(NotificationEventModel.id.in_(list(event_ids)))

        rows = list(self._session.scalars(query))
        if not rows:
            return []

        # A reserva adia a proxima tentativa ate o fim dela: vencida, o evento volta.
        self._session.execute(
            update(NotificationEventModel)
            .where(NotificationEventModel.id.in_([row.id for row in rows]))
            .values(
                lease_until=lease_until,
                next_attempt_at=lease_until,
                attempts=NotificationEventModel.attempts + 1,
            )
            .execution_options(synchronize_session=False)
        )

        return [
            PendingEvent(
                id=row.id,
                module=row.module,
                event_key=row.event_key,
                type=row.type,
                occurred_at=row.occurred_at,
                payload=row.payload or {},
                attempts=row.attempts + 1,
                received_at=row.received_at,
            )
            for row in rows
        ]

    def release(self, event_id: uuid.UUID, next_attempt_at: datetime) -> None:
        self._session.execute(
            update(NotificationEventModel)
            .where(
                NotificationEventModel.id == event_id,
                NotificationEventModel.processed_at.is_(None),
            )
            .values(next_attempt_at=next_attempt_at, lease_until=None)
            .execution_options(synchronize_session=False)
        )

    def complete(self, event_id: uuid.UUID, processed_at: datetime) -> bool:
        # So o primeiro a concluir muda a linha: o segundo despachante, com a reserva
        # vencida no meio do caminho, recebe `False` e nao envia o push de novo.
        result = self._session.execute(
            update(NotificationEventModel)
            .where(
                NotificationEventModel.id == event_id,
                NotificationEventModel.processed_at.is_(None),
            )
            .values(processed_at=processed_at, payload=null(), lease_until=None)
            .execution_options(synchronize_session=False)
        )
        return bool(getattr(result, "rowcount", 0))

    def delete_older_than(self, cutoff: datetime, limit: int) -> int:
        # A chave do evento fica 30 dias, para a idempotencia (D15); o pendente vencido
        # tambem sai. O evento com aviso ainda na central espera o aviso sair primeiro.
        batch = (
            select(NotificationEventModel.id)
            .where(
                NotificationEventModel.occurred_at < cutoff,
                ~exists().where(NotificationModel.event_id == NotificationEventModel.id),
            )
            .order_by(NotificationEventModel.occurred_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
            .scalar_subquery()
        )
        result = self._session.execute(
            delete(NotificationEventModel)
            .where(NotificationEventModel.id.in_(batch))
            .execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)
