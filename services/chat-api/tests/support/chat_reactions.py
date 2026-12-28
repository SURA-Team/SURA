"""Apoio aos testes das reacoes (SPEC-030, historia 1).

Chama `setMessageReaction`, `removeMessageReaction` e `listMessageReactions` pelo cliente de
teste e monta o canal geral e o canal da propriedade inativa (conversa so leitura).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_realtime import db_now, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.participation import open_period

BASE = "/api/v1/chat/conversations"
THUMBS = "\U0001f44d"
HEART = "\u2764\ufe0f"
PARTY = "\U0001f389"


def react(
    app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    user_id: str,
    emoji: str,
    *permissions: str,
) -> Any:
    return app.client.put(
        f"{BASE}/{conversation_id}/messages/{message_id}/reaction",
        json={"emoji": emoji},
        headers=token(user_id, *permissions),
    )


def unreact(
    app: ChatTestApp, conversation_id: str, message_id: str, user_id: str, *permissions: str
) -> Any:
    return app.client.delete(
        f"{BASE}/{conversation_id}/messages/{message_id}/reaction",
        headers=token(user_id, *permissions),
    )


def reactions_of(
    app: ChatTestApp, conversation_id: str, message_id: str, user_id: str, **params: Any
) -> Any:
    return app.client.get(
        f"{BASE}/{conversation_id}/messages/{message_id}/reactions",
        params=params,
        headers=token(user_id),
    )


def message_in_list(
    app: ChatTestApp, conversation_id: str, message_id: str, user_id: str, *permissions: str
) -> dict[str, Any]:
    response = app.client.get(
        f"{BASE}/{conversation_id}/messages", headers=token(user_id, *permissions)
    )
    assert response.status_code == 200, response.text
    return next(item for item in response.json()["data"]["items"] if item["id"] == message_id)


def general_channel_with(engine: Engine, *user_ids: str) -> str:
    """O canal geral (criado pela migracao), com os colaboradores dentro desde agora."""

    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        general = repos.conversations.get_general_channel()
        for user_id in user_ids:
            repos.conversations.open_participation(general.id, open_period(user_id, at))
    return general.id


def property_channel_with(engine: Engine, property_id: str, *user_ids: str) -> str:
    at = db_now(engine)
    with unit_of_work(engine)() as repos:
        channel = repos.conversations.get_or_create_property_channel(property_id, at)
        for user_id in user_ids:
            repos.conversations.open_participation(channel.id, open_period(user_id, at))
    return channel.id


def reaction_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM message_reactions")).scalar_one()
