"""Apoio aos testes das favoritas (SPEC-034, historia 2).

Chama `favoriteMessage`, `unfavoriteMessage`, `listFavoriteMessages` e
`listConversationMessages` pelo cliente de teste. As mensagens sao montadas pelo
`sendMessage` (`chat_pins.send`).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

BASE = "/api/v1/chat/conversations"
FAVORITES = "/api/v1/chat/favorites"


def favorite(app: ChatTestApp, conversation_id: str, message_id: str, user_id: str) -> Any:
    return app.client.put(
        f"{BASE}/{conversation_id}/messages/{message_id}/favorite", headers=token(user_id)
    )


def unfavorite(app: ChatTestApp, conversation_id: str, message_id: str, user_id: str) -> Any:
    return app.client.delete(
        f"{BASE}/{conversation_id}/messages/{message_id}/favorite", headers=token(user_id)
    )


def list_favorites(app: ChatTestApp, user_id: str, **params: Any) -> Any:
    return app.client.get(FAVORITES, params=params, headers=token(user_id))


def favorites_data(app: ChatTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    response = list_favorites(app, user_id, **params)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def all_favorite_ids(app: ChatTestApp, user_id: str, limit: int = 2) -> list[str]:
    """Os ids de todas as paginas, seguindo `nextCursor`."""

    ids: list[str] = []
    params: dict[str, Any] = {"limit": limit}
    while True:
        data = favorites_data(app, user_id, **params)
        ids.extend(item["message"]["id"] for item in data["items"])
        if data["nextCursor"] is None:
            return ids
        params = {"limit": limit, "cursor": data["nextCursor"]}


def conversation_messages(app: ChatTestApp, conversation_id: str, user_id: str) -> Any:
    return app.client.get(f"{BASE}/{conversation_id}/messages", headers=token(user_id))


def favorite_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM favorite_messages")).scalar_one()
