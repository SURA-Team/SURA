"""Apoio aos testes de citacao e thread (SPEC-030, historia 3).

Envia com `replyToMessageId` ou `threadRootId` pelo cliente de teste e le a thread
(`listThreadMessages`).
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token

BASE = "/api/v1/chat/conversations"


def send_reply(
    app: ChatTestApp,
    conversation_id: str,
    user_id: str,
    body: str,
    *permissions: str,
    reply_to: str | None = None,
    thread_root: str | None = None,
    extra: dict[str, Any] | None = None,
) -> Any:
    payload: dict[str, Any] = {"clientMessageId": str(uuid.uuid4()), "body": body}
    if reply_to is not None:
        payload["replyToMessageId"] = reply_to
    if thread_root is not None:
        payload["threadRootId"] = thread_root
    payload.update(extra or {})
    return app.client.post(
        f"{BASE}/{conversation_id}/messages", json=payload, headers=token(user_id, *permissions)
    )


def sent(response: Any) -> dict[str, Any]:
    assert response.status_code == 201, response.text
    return response.json()["data"]


def thread_of(
    app: ChatTestApp,
    conversation_id: str,
    root_id: str,
    user_id: str,
    *permissions: str,
    **params: Any,
) -> Any:
    return app.client.get(
        f"{BASE}/{conversation_id}/messages/{root_id}/thread",
        params=params,
        headers=token(user_id, *permissions),
    )


def list_items(
    app: ChatTestApp, conversation_id: str, user_id: str, **params: Any
) -> list[dict[str, Any]]:
    response = app.client.get(
        f"{BASE}/{conversation_id}/messages", params=params, headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def delete_message(app: ChatTestApp, conversation_id: str, message_id: str, user_id: str) -> None:
    response = app.client.delete(
        f"{BASE}/{conversation_id}/messages/{message_id}", headers=token(user_id)
    )
    assert response.status_code in (200, 204), response.text
