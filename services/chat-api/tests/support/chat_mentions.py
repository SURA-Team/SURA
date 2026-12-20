"""Apoio aos testes das mencoes (SPEC-030, historia 2).

Envia e edita mensagens com `mentions` pelo cliente de teste, monta o item de mencao e le o
que ficou gravado em `messages.mentions`.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

BASE = "/api/v1/chat/conversations"


def user_mention(body: str, name: str, user_id: str) -> dict[str, Any]:
    """Item `type: user` no lugar de `@<name>` dentro de `body`."""

    trecho = f"@{name}"
    return {"type": "user", "userId": user_id, "offset": body.index(trecho), "length": len(trecho)}


def everyone_mention(body: str) -> dict[str, Any]:
    return {"type": "everyone", "offset": body.index("@todos"), "length": len("@todos")}


def send_with_mentions(
    app: ChatTestApp,
    conversation_id: str,
    user_id: str,
    body: str,
    mentions: list[dict[str, Any]] | None,
    *permissions: str,
) -> Any:
    payload: dict[str, Any] = {"clientMessageId": str(uuid.uuid4()), "body": body}
    if mentions is not None:
        payload["mentions"] = mentions
    return app.client.post(
        f"{BASE}/{conversation_id}/messages", json=payload, headers=token(user_id, *permissions)
    )


def edit_with_mentions(
    app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    user_id: str,
    body: str,
    mentions: list[dict[str, Any]] | None,
) -> Any:
    payload: dict[str, Any] = {"body": body}
    if mentions is not None:
        payload["mentions"] = mentions
    return app.client.patch(
        f"{BASE}/{conversation_id}/messages/{message_id}", json=payload, headers=token(user_id)
    )


def stored_mentions(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT mentions FROM messages WHERE id = CAST(:id AS uuid)"), {"id": message_id}
        ).scalar_one()


def mentions_is_sql_null(engine: Engine, message_id: str) -> bool:
    """A coluna sem mencao e NULL no SQL, e nao `null` do JSON (`ck_messages_mentions_text`)."""
    with engine.connect() as connection:
        return bool(
            connection.execute(
                text("SELECT mentions IS NULL FROM messages WHERE id = CAST(:id AS uuid)"),
                {"id": message_id},
            ).scalar_one()
        )


def message_count(engine: Engine, conversation_id: str) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM messages WHERE conversation_id = CAST(:id AS uuid)"),
            {"id": conversation_id},
        ).scalar_one()
