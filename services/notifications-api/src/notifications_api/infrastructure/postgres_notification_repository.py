"""Repositorio PostgreSQL dos avisos da central (`notifications`).

As consultas da central (lista, resumo, itens nao lidos e marca de lido) entram com a
historia 2 (T068).
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from notifications_api.application.ports.repositories import NewNotification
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
