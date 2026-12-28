"""Apoio aos testes dos anexos (SPEC-029)."""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, FakeChatFiles, token
from chat_realtime import create_group, unit_of_work
from sqlalchemy import Engine, text

from chat_api.application.attachment_purge import PendingUnlinks
from chat_api.application.attachment_service import AttachmentVerifier

BASE = "/api/v1/chat/conversations"
JPEG = "image/jpeg"
PDF = "application/pdf"
M4A = "audio/mp4"


def group(app: ChatTestApp, engine: Engine, *members: str) -> str:
    """Grupo do `dono` com os membros (padrao `u-ana`), todos ativos."""

    members = members or ("u-ana",)
    for user_id in ("dono", *members):
        app.users.put(user_id)
    return create_group(engine, "dono", *members)


def send(
    app: ChatTestApp,
    conversation_id: str,
    user_id: str,
    kind: str,
    attachments: list[dict[str, Any]] | None,
    *,
    body: str | None = None,
    client_message_id: str | None = None,
    **extra: Any,
) -> Any:
    payload: dict[str, Any] = {
        "clientMessageId": client_message_id or str(uuid.uuid4()),
        "kind": kind,
        **extra,
    }
    if attachments is not None:
        payload["attachments"] = attachments
    if body is not None:
        payload["body"] = body
    return app.client.post(
        f"{BASE}/{conversation_id}/messages", json=payload, headers=token(user_id)
    )


def files(*file_ids: str) -> list[dict[str, Any]]:
    return [{"fileId": file_id} for file_id in file_ids]


def attachment_url(
    app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    attachment_id: str,
    user_id: str,
) -> Any:
    return app.client.get(
        f"{BASE}/{conversation_id}/messages/{message_id}/attachments/{attachment_id}/url",
        headers=token(user_id),
    )


def message_of(
    app: ChatTestApp, conversation_id: str, message_id: str, user_id: str
) -> dict[str, Any]:
    response = app.client.get(
        f"{BASE}/{conversation_id}/messages", headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return next(
        item for item in response.json()["data"]["items"] if item["id"] == message_id
    )


def verifier(engine: Engine, fake: FakeChatFiles, **kwargs: Any) -> AttachmentVerifier:
    return AttachmentVerifier(unit_of_work(engine), fake, **kwargs)


def pending_unlinks(engine: Engine, fake: FakeChatFiles) -> PendingUnlinks:
    return PendingUnlinks(unit_of_work(engine), fake)


def rows(engine: Engine, sql: str, **params: Any) -> list[tuple[Any, ...]]:
    with engine.connect() as connection:
        return [tuple(row) for row in connection.execute(text(sql), params)]


def attachment_statuses(engine: Engine, message_id: str) -> list[str]:
    return [
        row[0]
        for row in rows(
            engine,
            "SELECT status FROM message_attachments WHERE message_id = :id ORDER BY position",
            id=message_id,
        )
    ]


def age_attachments(engine: Engine, message_id: str, minutes: int) -> None:
    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE message_attachments SET status_changed_at = now() - "
                "make_interval(mins => :minutes) WHERE message_id = :id"
            ),
            {"minutes": minutes, "id": message_id},
        )
