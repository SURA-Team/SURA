"""Entradas e saidas do contrato de Notificacoes, em camelCase (ADR-010).

Campo desconhecido e `null` explicito sao recusados (`additionalProperties: false` e
campos sem `nullable` no contrato): os opcionais tem o tipo sem `None` e o padrao `None`,
que o Pydantic nao valida. Os tipos de aviso e os `params` de cada um sao conferidos pelo
catalogo, na aplicacao (D6), e nao por uma lista fixa aqui: o tipo novo entra so pelo
catalogo (SC-005).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, StrictInt, StringConstraints

from notifications_api.api.validation import StrictModel
from notifications_api.application.notification_center import (
    NotificationPage,
    UnreadItems,
    UnreadSummary,
)
from notifications_api.application.ports.repositories import StoredNotification
from notifications_api.application.publish_notifications import (
    EventCommand,
    PublishResult,
    RecipientCommand,
)
from notifications_api.domain.notification import card_key_for

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]
EventKeyStr = Annotated[str, StringConstraints(min_length=1, max_length=128)]
ParamValue = Annotated[str, StringConstraints(max_length=300)]
# `int32` do contrato.
INT32_MAX = 2_147_483_647


class NotificationRecipientInput(StrictModel):
    userId: IdentifierStr
    pendingCount: Annotated[StrictInt, Field(ge=1, le=INT32_MAX)] = None  # type: ignore[assignment]


class NotificationEventInput(StrictModel):
    eventKey: EventKeyStr
    type: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    occurredAt: AwareDatetime
    actorId: IdentifierStr = None  # type: ignore[assignment]
    recipients: Annotated[list[NotificationRecipientInput], Field(min_length=1, max_length=500)]
    itemId: IdentifierStr
    groupKey: EventKeyStr = None  # type: ignore[assignment]
    params: Annotated[dict[str, ParamValue], Field(max_length=10)] = None  # type: ignore[assignment]

    def to_command(self) -> EventCommand:
        return EventCommand(
            event_key=self.eventKey,
            type=self.type,
            occurred_at=self.occurredAt,
            actor_id=self.actorId,
            recipients=tuple(
                RecipientCommand(user_id=recipient.userId, pending_count=recipient.pendingCount)
                for recipient in self.recipients
            ),
            item_id=self.itemId,
            group_key=self.groupKey,
            params=dict(self.params or {}),
        )


class PublishNotificationsInput(StrictModel):
    events: Annotated[list[NotificationEventInput], Field(min_length=1, max_length=100)]


def present_publish_results(results: list[PublishResult]) -> dict[str, object]:
    """`data` de `PublishNotificationsEnvelope`: um resultado por evento, na ordem do pedido."""

    return {
        "results": [
            {"eventKey": result.event_key, "outcome": result.outcome} for result in results
        ]
    }


# Aparelho (registerPushDevice e removePushDevice; D9)

DeviceIdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=256)]


class PushDeviceInput(StrictModel):
    deviceIdentifier: DeviceIdentifierStr
    platform: Literal["android", "ios"]
    pushToken: Annotated[str, StringConstraints(min_length=1, max_length=4096)]


class PushDeviceRemovalInput(StrictModel):
    deviceIdentifier: DeviceIdentifierStr


# Central (T069; D10 e D11)

ModuleStr = Literal["chat", "tasks", "files", "users", "profile"]


class ListNotificationsQuery(StrictModel):
    cursor: Annotated[str, StringConstraints(min_length=1, max_length=256)] = None  # type: ignore[assignment]
    limit: Annotated[int, Field(ge=1, le=100)] = 30


class UnreadItemsQuery(StrictModel):
    module: ModuleStr


class NotificationItemsReference(StrictModel):
    module: ModuleStr
    itemIds: Annotated[list[IdentifierStr], Field(min_length=1, max_length=100)]


class MarkNotificationsAsReadInput(StrictModel):
    """Exatamente um dos dois campos; com os dois ou sem nenhum, `VALIDATION_ERROR`."""

    notificationIds: Annotated[list[uuid.UUID], Field(min_length=1, max_length=100)] = None  # type: ignore[assignment]
    items: NotificationItemsReference = None  # type: ignore[assignment]


def present_notification(notification: StoredNotification) -> dict[str, object]:
    """Um `Notification` do contrato; `actor` so quando ha autor, `name` so quando ha nome."""

    data: dict[str, object] = {
        "id": str(notification.id),
        "type": notification.type,
        "module": notification.module,
        "title": notification.title,
        "summary": notification.summary,
        "occurredAt": _utc_iso(notification.occurred_at),
        "isRead": notification.read_at is not None,
        "itemId": notification.item_id,
        "target": {
            "screen": notification.target_screen,
            "params": dict(notification.target_params),
        },
    }
    if notification.actor_id is not None:
        actor: dict[str, str] = {"id": notification.actor_id}
        if notification.actor_name:
            actor["name"] = notification.actor_name
        data["actor"] = actor
    if notification.group_key:
        # O mesmo `groupId` do push agrupado (DEC-115, q2): a chave do cartao, sem dado do item.
        data["groupId"] = card_key_for(notification.module, notification.group_key)
    return data


def present_page(page: NotificationPage) -> dict[str, object]:
    data: dict[str, object] = {"items": [present_notification(item) for item in page.items]}
    if page.next_cursor is not None:
        data["nextCursor"] = page.next_cursor
    return data


def present_summary(summary: UnreadSummary) -> dict[str, object]:
    return {
        "unreadCount": summary.unread_count,
        "modules": [
            {
                "module": module.module,
                "unreadCount": module.unread_count,
                "unreadItemCount": module.unread_item_count,
            }
            for module in summary.modules
        ],
    }


def present_unread_items(items: UnreadItems) -> dict[str, object]:
    return {"module": items.module, "itemIds": items.item_ids, "hasMore": items.has_more}


def _utc_iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
