"""Apoio aos testes das mensagens fixadas (SPEC-034, historia 1).

Monta mensagens pelo `sendMessage` e chama `pinMessage`, `unpinMessage` e
`getConversation` pelo cliente de teste. As fixadas e o relogio sao ajustados por SQL,
como o vencimento pede (pesquisa da SPEC-034, R3).
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

BASE = "/api/v1/chat/conversations"
MANAGE = "chat.channels.manage"
PUBLISH_GENERAL = "chat.generalChannel.publish"


def send(
    app: ChatTestApp, conversation_id: str, user_id: str, *permissions: str, body: str = "Aviso"
) -> dict[str, Any]:
    response = app.client.post(
        f"{BASE}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id, *permissions),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def pin(
    app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    user_id: str,
    *permissions: str,
    duration: str = "sevenDays",
) -> Any:
    return app.client.put(
        f"{BASE}/{conversation_id}/messages/{message_id}/pin",
        json={"duration": duration},
        headers=token(user_id, *permissions),
    )


def unpin(
    app: ChatTestApp, conversation_id: str, message_id: str, user_id: str, *permissions: str
) -> Any:
    return app.client.delete(
        f"{BASE}/{conversation_id}/messages/{message_id}/pin",
        headers=token(user_id, *permissions),
    )


def conversation(app: ChatTestApp, conversation_id: str, user_id: str, *permissions: str) -> Any:
    response = app.client.get(f"{BASE}/{conversation_id}", headers=token(user_id, *permissions))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def pinned_ids(app: ChatTestApp, conversation_id: str, user_id: str, *permissions: str) -> list:
    data = conversation(app, conversation_id, user_id, *permissions)
    return [item["message"]["id"] for item in data["pinnedMessages"]]


def assert_error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    error = response.json()["error"]
    assert error["code"] == code
    return error


def pinned_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM pinned_messages")).scalar_one()


def expire_pin(engine: Engine, message_id: str) -> None:
    """Poe o prazo da fixada no passado, como se o tempo tivesse passado."""

    with engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE pinned_messages SET pinned_at = now() - interval '8 days',"
                " expires_at = now() - interval '1 day' WHERE message_id = :id"
            ),
            {"id": message_id},
        )
