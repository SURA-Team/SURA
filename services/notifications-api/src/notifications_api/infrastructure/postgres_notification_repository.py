"""Repositorio PostgreSQL dos avisos da central (`notifications`).

Gravacao pelo despacho, contagem do grupo do push (D7) e as consultas da central: lista
por cursor, resumo, itens nao lidos e marca de lido (T068; D10 e D11).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import ColumnElement, delete, distinct, func, select, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from notifications_api.application.ports.repositories import (
    ModuleUnread,
    NewNotification,
    StoredNotification,
)
from notifications_api.infrastructure.database.models import NotificationModel

UNIQUE_EVENT_RECIPIENT = "uq_notifications_event_recipient"


class PostgresNotificationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_many(self, notifications: Sequence[NewNotification]) -> list[uuid.UUID]:
        if not notifications:
            return []
        statement = (
            insert(NotificationModel)
            .values(
                [
                    {
                        "id": notification.id,
                        "event_id": notification.event_id,
                        "recipient_id": notification.recipient_id,
                        "module": notification.module,
                        "type": notification.type,
                        "item_id": notification.item_id,
                        "group_key": notification.group_key,
                        "title": notification.title,
                        "summary": notification.summary,
                        "actor_id": notification.actor_id,
                        "actor_name": notification.actor_name,
                        "target_screen": notification.target_screen,
                        "target_params": dict(notification.target_params),
                        "occurred_at": notification.occurred_at,
                        "created_at": notification.created_at,
                    }
                    for notification in notifications
                ]
            )
            # A unicidade de evento e destinatario impede o aviso dobrado (D4, passo 4).
            .on_conflict_do_nothing(constraint=UNIQUE_EVENT_RECIPIENT)
            .returning(NotificationModel.id)
        )
        return list(self._session.execute(statement).scalars())

    def count_group(
        self, recipient_id: str, module: str, group_key: str, since: datetime
    ) -> dict[str, int]:
        rows = self._session.execute(
            select(NotificationModel.type, func.count())
            .where(
                NotificationModel.recipient_id == recipient_id,
                NotificationModel.module == module,
                NotificationModel.group_key == group_key,
                NotificationModel.occurred_at >= since,
            )
            .group_by(NotificationModel.type)
        )
        return {notification_type: count for notification_type, count in rows}

    def count_group_items(
        self, recipient_id: str, module: str, group_key: str, since: datetime
    ) -> int:
        count = self._session.scalar(
            select(func.count(distinct(NotificationModel.item_id))).where(
                NotificationModel.recipient_id == recipient_id,
                NotificationModel.module == module,
                NotificationModel.group_key == group_key,
                NotificationModel.occurred_at >= since,
            )
        )
        return int(count or 0)

    # Central (T068; D10 e D11). Toda consulta filtra `occurred_at >= since`, o inicio da
    # guarda de 30 dias, mesmo que a rotina diaria atrase (FR-019).

    def page(
        self,
        recipient_id: str,
        since: datetime,
        before: tuple[datetime, uuid.UUID] | None,
        limit: int,
    ) -> list[StoredNotification]:
        query = select(NotificationModel).where(
            NotificationModel.recipient_id == recipient_id,
            NotificationModel.occurred_at >= since,
        )
        if before is not None:
            # Cursor estavel com avisos na mesma hora: compara a dupla (data, id), na
            # ordem do indice `ix_notifications_center`.
            query = query.where(
                tuple_(NotificationModel.occurred_at, NotificationModel.id) < tuple_(*before)
            )
        rows = self._session.scalars(
            query.order_by(NotificationModel.occurred_at.desc(), NotificationModel.id.desc())
            .limit(limit)
        )
        return [
            StoredNotification(
                id=row.id,
                type=row.type,
                module=row.module,
                item_id=row.item_id,
                title=row.title,
                summary=row.summary,
                actor_id=row.actor_id,
                actor_name=row.actor_name,
                target_screen=row.target_screen,
                target_params=dict(row.target_params or {}),
                occurred_at=row.occurred_at,
                read_at=row.read_at,
                group_key=row.group_key,
            )
            for row in rows
        ]

    def unread_by_module(self, recipient_id: str, since: datetime) -> list[ModuleUnread]:
        rows = self._session.execute(
            select(
                NotificationModel.module,
                func.count(),
                func.count(distinct(NotificationModel.item_id)),
            )
            .where(*self._unread(recipient_id, since))
            .group_by(NotificationModel.module)
            .order_by(NotificationModel.module)
        )
        return [
            ModuleUnread(module=module, unread_count=count, unread_item_count=items)
            for module, count, items in rows
        ]

    def unread_items(
        self, recipient_id: str, module: str, since: datetime, limit: int
    ) -> list[str]:
        latest = func.max(NotificationModel.occurred_at)
        rows = self._session.execute(
            select(NotificationModel.item_id)
            .where(*self._unread(recipient_id, since), NotificationModel.module == module)
            .group_by(NotificationModel.item_id)
            .order_by(latest.desc(), NotificationModel.item_id.desc())
            .limit(limit)
        )
        return [item_id for (item_id,) in rows]

    def mark_read(
        self,
        recipient_id: str,
        since: datetime,
        read_at: datetime,
        *,
        notification_ids: Sequence[uuid.UUID] | None = None,
        module: str | None = None,
        item_ids: Sequence[str] | None = None,
    ) -> int:
        statement = update(NotificationModel).where(*self._unread(recipient_id, since))
        if notification_ids is not None:
            statement = statement.where(NotificationModel.id.in_(list(notification_ids)))
        if module is not None:
            statement = statement.where(NotificationModel.module == module)
        if item_ids is not None:
            statement = statement.where(NotificationModel.item_id.in_(list(item_ids)))
        # So os nao lidos mudam: o aviso ja lido mantem a primeira hora de leitura.
        result = self._session.execute(
            statement.values(read_at=read_at).execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)

    def unread_count(self, recipient_id: str, since: datetime) -> int:
        count = self._session.scalar(
            select(func.count()).select_from(NotificationModel).where(
                *self._unread(recipient_id, since)
            )
        )
        return int(count or 0)

    def delete_older_than(self, cutoff: datetime, limit: int) -> int:
        # A leitura ja deixa de fora o aviso vencido (FR-019); aqui ele sai do banco.
        batch = (
            select(NotificationModel.id)
            .where(NotificationModel.occurred_at < cutoff)
            .order_by(NotificationModel.occurred_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
            .scalar_subquery()
        )
        result = self._session.execute(
            delete(NotificationModel)
            .where(NotificationModel.id.in_(batch))
            .execution_options(synchronize_session=False)
        )
        return int(getattr(result, "rowcount", 0) or 0)

    @staticmethod
    def _unread(recipient_id: str, since: datetime) -> tuple[ColumnElement[bool], ...]:
        return (
            NotificationModel.recipient_id == recipient_id,
            NotificationModel.read_at.is_(None),
            NotificationModel.occurred_at >= since,
        )
