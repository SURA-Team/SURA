"""Apoio dos testes do despacho e da central (SPEC-040, historias 1 e 2).

- `seed_notification` grava um aviso direto no banco, com o evento ja processado, para os
  testes da central escolherem data, modulo, item e lido;
- `event` e `publish` montam e publicam eventos pela rota interna, com o token do
  consumidor do modulo;
- `register_device` registra um aparelho pela rota publica.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from notifications_app import NotificationsTestApp, service_headers
from sqlalchemy.orm import Session, sessionmaker
from stubs import user_token

from notifications_api.infrastructure.database import (
    NotificationEventModel,
    NotificationModel,
)

PUBLISH_PATH = "/api/v1/notifications/events"
DEVICE_PATH = "/api/v1/notifications/push-device"

CONSUMER_BY_MODULE = {
    "users": "usuarios",
    "files": "arquivos",
    "profile": "arquivos",
    "chat": "chat",
    "tasks": "gerenciamento-de-tarefas",
}


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def event(
    key: str,
    notification_type: str,
    occurred_at: datetime,
    recipients: list[str] | list[dict[str, Any]],
    item_id: str,
    *,
    params: dict[str, str] | None = None,
    actor_id: str | None = None,
    group_key: str | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "eventKey": key,
        "type": notification_type,
        "occurredAt": iso(occurred_at),
        "recipients": [
            recipient if isinstance(recipient, dict) else {"userId": recipient}
            for recipient in recipients
        ],
        "itemId": item_id,
        "params": params or {},
    }
    if actor_id is not None:
        body["actorId"] = actor_id
    if group_key is not None:
        body["groupKey"] = group_key
    return body


def publish(app: NotificationsTestApp, *events: dict[str, Any]) -> Any:
    module = events[0]["type"].split(".", 1)[0]
    response = app.client.post(
        PUBLISH_PATH,
        json={"events": list(events)},
        headers=service_headers(CONSUMER_BY_MODULE[module]),
    )
    assert response.status_code == 202, response.text
    return response


def register_device(
    app: NotificationsTestApp,
    user_id: str,
    device_identifier: str,
    push_token: str,
    platform: str = "android",
) -> None:
    response = app.client.put(
        DEVICE_PATH,
        json={
            "deviceIdentifier": device_identifier,
            "platform": platform,
            "pushToken": push_token,
        },
        headers=user_token(user_id),
    )
    assert response.status_code == 204, response.text


def seed_notification(
    session_factory: sessionmaker[Session],
    recipient_id: str,
    occurred_at: datetime,
    *,
    module: str = "files",
    notification_type: str = "files.fileReleased",
    item_id: str = "file-1",
    read_at: datetime | None = None,
    actor_id: str | None = None,
    actor_name: str | None = None,
    notification_id: uuid.UUID | None = None,
) -> uuid.UUID:
    """Grava o aviso e o evento dele, ja processado (sem `payload`)."""

    event_id = uuid.uuid4()
    identifier = notification_id or uuid.uuid4()
    with session_factory.begin() as session:
        session.add(
            NotificationEventModel(
                id=event_id,
                module=module,
                event_key=f"seed-{event_id}",
                type=notification_type,
                occurred_at=occurred_at,
                payload=None,
                attempts=1,
                next_attempt_at=occurred_at,
                received_at=occurred_at,
                processed_at=occurred_at,
            )
        )
        session.flush()
        session.add(
            NotificationModel(
                id=identifier,
                event_id=event_id,
                recipient_id=recipient_id,
                module=module,
                type=notification_type,
                item_id=item_id,
                group_key=f"{notification_type}:{item_id}",
                title="Arquivo liberado",
                summary='"Planta" já aparece em Ver arquivos.',
                actor_id=actor_id,
                actor_name=actor_name,
                target_screen="file",
                target_params={"fileId": item_id},
                occurred_at=occurred_at,
                read_at=read_at,
                created_at=occurred_at,
            )
        )
    return identifier
