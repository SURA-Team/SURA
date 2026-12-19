"""Tabela `notification_outbox` do users-api (SPEC-040, D3).

`stage_notification` grava o pedido dentro da transacao de quem cria o fato: se ela for
desfeita, o pedido tambem e. A mesma `eventKey` nao grava outro pedido, para a retomada
de uma operacao nao repetir o aviso.

`PostgresNotificationOutbox` reserva, apaga e reagenda os pedidos para a rotina e para a
publicacao imediata. A reserva usa `FOR UPDATE SKIP LOCKED` e leva `next_attempt_at`
para o fim da reserva, numa transacao curta: a chamada ao Servico de Notificacoes
acontece fora dela.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert as postgresql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker
from sura_common.notifications import NotificationEvent

from users_api.application.ports.notification_outbox import OutboxEntry
from users_api.infrastructure.database.models import NotificationOutboxModel


def stage_notification(session: Session, event: NotificationEvent, now: datetime) -> None:
    """Grava o pedido de envio na transacao aberta em `session`.

    Repetir a mesma `eventKey` nao grava outro pedido.
    """

    values = {
        "id": str(uuid.uuid4()),
        "event_key": event.event_key,
        "event": event.to_payload(),
        "attempts": 0,
        "next_attempt_at": now,
        "last_error": None,
        "created_at": now,
    }
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        statement = postgresql_insert(NotificationOutboxModel).values(**values)
    elif dialect == "sqlite":
        statement = sqlite_insert(NotificationOutboxModel).values(**values)
    else:  # pragma: no cover - so PostgreSQL e o SQLite dos testes
        raise RuntimeError(f"Banco sem suporte ao pedido de envio: {dialect}.")
    session.execute(statement.on_conflict_do_nothing(index_elements=["event_key"]))


class PostgresNotificationOutbox:
    """Reserva, conclusao e limpeza dos pedidos de envio."""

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
                delete(NotificationOutboxModel).where(
                    NotificationOutboxModel.created_at < cutoff
                )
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
            entries = [_to_entry(model) for model in models]
            if models:
                session.execute(
                    update(NotificationOutboxModel)
                    .where(NotificationOutboxModel.id.in_([model.id for model in models]))
                    .values(next_attempt_at=lease_until)
                    .execution_options(synchronize_session=False)
                )
            return entries


def _to_entry(model: NotificationOutboxModel) -> OutboxEntry:
    return OutboxEntry(
        entry_id=model.id,
        event=NotificationEvent.from_payload(model.event),
        attempts=model.attempts,
        created_at=_ensure_aware(model.created_at),
    )


def _ensure_aware(value: datetime) -> datetime:
    # O SQLite dos testes devolve datas sem fuso; o PostgreSQL devolve em UTC.
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
