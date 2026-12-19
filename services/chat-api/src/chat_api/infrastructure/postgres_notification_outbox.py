"""Tabela `notification_outbox` do chat-api (SPEC-028, T032; pesquisa R4, decisão D4).

`PostgresNotificationOutboxWriter` grava o pedido na sessão do `UnitOfWork`, na transação
da mensagem: se ela for desfeita, o pedido também é. A mesma `eventKey` não grava outro
pedido.

`PostgresNotificationOutbox` reserva, apaga e reagenda os pedidos para a rotina e para a
publicação logo depois do commit. A reserva usa `FOR UPDATE SKIP LOCKED` e leva
`next_attempt_at` para o fim da reserva, numa transação curta: a chamada ao Serviço de
Notificações acontece fora dela. É o repositório da SPEC-040 no `files-api`.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session, sessionmaker
from sura_common.notifications import NotificationEvent

from chat_api.application.ports.notifications import OutboxEntry
from chat_api.infrastructure.database.models import NotificationOutboxModel


class PostgresNotificationOutboxWriter:
    """Grava o pedido de envio na sessão recebida."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def stage(self, event: NotificationEvent, now: datetime) -> None:
        self._session.execute(
            insert(NotificationOutboxModel)
            .values(
                id=str(uuid.uuid4()),
                event_key=event.event_key,
                event=event.to_payload(),
                attempts=0,
                next_attempt_at=now,
                last_error=None,
                created_at=now,
            )
            .on_conflict_do_nothing(index_elements=["event_key"])
        )


class PostgresNotificationOutbox:
    """Reserva, conclusão e limpeza dos pedidos de envio."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def claim_due(
        self, now: datetime, lease_until: datetime, limit: int
    ) -> list[OutboxEntry]:
        return self._claim(now, lease_until, limit, event_keys=None)

    def claim_keys(
        self, event_keys: Sequence[str], now: datetime, lease_until: datetime
    ) -> list[OutboxEntry]:
        if not event_keys:
            return []
        return self._claim(now, lease_until, len(event_keys), event_keys=event_keys)

    def delete(self, entry_ids: Sequence[str]) -> None:
        if not entry_ids:
            return
        with self._session_factory.begin() as session:
            session.execute(
                delete(NotificationOutboxModel).where(
                    NotificationOutboxModel.id.in_(list(entry_ids))
                )
            )

    def reschedule(
        self,
        entry_id: str,
        attempts: int,
        next_attempt_at: datetime,
        last_error: str | None,
    ) -> None:
        with self._session_factory.begin() as session:
            session.execute(
                update(NotificationOutboxModel)
                .where(NotificationOutboxModel.id == entry_id)
                .values(
                    attempts=attempts,
                    next_attempt_at=next_attempt_at,
                    last_error=last_error[:64] if last_error else None,
                )
            )

    def purge_created_before(self, cutoff: datetime) -> int:
        with self._session_factory.begin() as session:
            result = session.execute(
                delete(NotificationOutboxModel).where(NotificationOutboxModel.created_at < cutoff)
            )
            return result.rowcount or 0

    def _claim(
        self,
        now: datetime,
        lease_until: datetime,
        limit: int,
        event_keys: Sequence[str] | None,
    ) -> list[OutboxEntry]:
        conditions = [NotificationOutboxModel.next_attempt_at <= now]
        if event_keys is not None:
            conditions.append(NotificationOutboxModel.event_key.in_(list(event_keys)))

        with self._session_factory.begin() as session:
            models = session.scalars(
                select(NotificationOutboxModel)
                .where(*conditions)
                .order_by(NotificationOutboxModel.next_attempt_at, NotificationOutboxModel.id)
                .limit(limit)
                .with_for_update(skip_locked=True)
            ).all()
            entries = [
                OutboxEntry(
                    entry_id=model.id,
                    event=NotificationEvent.from_payload(model.event),
                    attempts=model.attempts,
                    created_at=model.created_at,
                )
                for model in models
            ]
            if models:
                session.execute(
                    update(NotificationOutboxModel)
                    .where(NotificationOutboxModel.id.in_([model.id for model in models]))
                    .values(next_attempt_at=lease_until)
                    .execution_options(synchronize_session=False)
                )
            return entries
