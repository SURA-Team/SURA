"""Apoio dos testes do contador de não lidas e do silêncio (SPEC-028).

Chamadas pela API (`getChatUnreadSummary`, `muteConversation`, `unmuteConversation`,
`sendMessage`, `markConversationRead` e a lista), a conversa 1 pra 1 em Solicitações e o
vencimento do silêncio, feito direto no banco (o prazo é contado pelo relógio dele).
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

BASE = "/api/v1/chat"
CONVERSATIONS = f"{BASE}/conversations"
UNREAD_SUMMARY = f"{BASE}/unread-summary"


def send(app: ChatTestApp, conversation_id: str, user_id: str, body: str = "oi") -> dict[str, Any]:
    response = app.client.post(
        f"{CONVERSATIONS}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def read(app: ChatTestApp, conversation_id: str, user_id: str, seq: int) -> None:
    response = app.client.post(
        f"{CONVERSATIONS}/{conversation_id}/read",
        json={"lastReadSeq": seq},
        headers=token(user_id),
    )
    assert response.status_code == 204, response.text


def unread_summary(app: ChatTestApp, user_id: str) -> Any:
    return app.client.get(UNREAD_SUMMARY, headers=token(user_id))


def unread_total(app: ChatTestApp, user_id: str) -> int:
    response = unread_summary(app, user_id)
    assert response.status_code == 200, response.text
    return response.json()["data"]["unreadTotal"]


def mute(app: ChatTestApp, conversation_id: str, user_id: str, duration: str = "eightHours") -> Any:
    return app.client.put(
        f"{CONVERSATIONS}/{conversation_id}/mute",
        json={"duration": duration},
        headers=token(user_id),
    )


def unmute(app: ChatTestApp, conversation_id: str, user_id: str) -> Any:
    return app.client.delete(f"{CONVERSATIONS}/{conversation_id}/mute", headers=token(user_id))


def list_item(app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any] | None:
    response = app.client.get(CONVERSATIONS, params={"limit": 100}, headers=token(user_id))
    assert response.status_code == 200, response.text
    return next(
        (i for i in response.json()["data"]["items"] if i["id"] == conversation_id), None
    )


def detail(app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = app.client.get(f"{CONVERSATIONS}/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def open_direct(app: ChatTestApp, user_id: str, colleague: str) -> str:
    response = app.client.post(
        f"{BASE}/direct-conversations", json={"userId": colleague}, headers=token(user_id)
    )
    assert response.status_code in (200, 201), response.text
    return response.json()["data"]["id"]


def archive_request(app: ChatTestApp, conversation_id: str, user_id: str) -> None:
    response = app.client.post(
        f"{BASE}/conversation-requests/{conversation_id}/archive", headers=token(user_id)
    )
    assert response.status_code == 204, response.text


def leave(app: ChatTestApp, conversation_id: str, user_id: str) -> None:
    response = app.client.post(f"{CONVERSATIONS}/{conversation_id}/leave", headers=token(user_id))
    assert response.status_code == 204, response.text


def expire_mute(engine: Engine, conversation_id: str, user_id: str) -> None:
    """Faz o prazo do silêncio vigente ter acabado há um minuto, pelo relógio do banco."""

    with engine.begin() as connection:
        updated = connection.execute(
            text(
                """
                UPDATE conversation_mutes AS m
                SET muted_at = now() - interval '8 hours 1 minute',
                    muted_until = now() - interval '1 minute'
                FROM conversation_participants AS p
                WHERE m.participant_id = p.id
                  AND p.conversation_id = :c AND p.user_id = :u AND p.left_at IS NULL
                """
            ),
            {"c": conversation_id, "u": user_id},
        ).rowcount
    assert updated == 1


def mute_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM conversation_mutes")).scalar_one()
