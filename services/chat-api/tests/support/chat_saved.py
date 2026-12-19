"""Apoio aos testes das favoritas e das categorias (SPEC-034, historias 2 e 3).

Chama `favoriteMessage`, `unfavoriteMessage`, `listFavoriteMessages`,
`listConversationMessages` e as operacoes das categorias pelo cliente de teste. As
mensagens sao montadas pelo `sendMessage` (`chat_pins.send`).
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

BASE = "/api/v1/chat/conversations"
FAVORITES = "/api/v1/chat/favorites"
CATEGORIES = "/api/v1/chat/categories"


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


# Categorias (historia 3)


def create_category(app: ChatTestApp, user_id: str, name: str) -> Any:
    return app.client.post(CATEGORIES, json={"name": name}, headers=token(user_id))


def new_category(app: ChatTestApp, user_id: str, name: str) -> str:
    """Cria a categoria e devolve o `id`."""

    response = create_category(app, user_id, name)
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def list_categories(app: ChatTestApp, user_id: str) -> Any:
    return app.client.get(CATEGORIES, headers=token(user_id))


def categories_data(app: ChatTestApp, user_id: str) -> dict[str, Any]:
    response = list_categories(app, user_id)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def rename_category(app: ChatTestApp, user_id: str, category_id: str, name: str) -> Any:
    return app.client.patch(
        f"{CATEGORIES}/{category_id}", json={"name": name}, headers=token(user_id)
    )


def delete_category(app: ChatTestApp, user_id: str, category_id: str) -> Any:
    return app.client.delete(f"{CATEGORIES}/{category_id}", headers=token(user_id))


def set_categories(
    app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    user_id: str,
    category_ids: list[str],
) -> Any:
    return app.client.put(
        f"{BASE}/{conversation_id}/messages/{message_id}/categories",
        json={"categoryIds": category_ids},
        headers=token(user_id),
    )


def category_messages(app: ChatTestApp, user_id: str, category_id: str, **params: Any) -> Any:
    return app.client.get(
        f"{CATEGORIES}/{category_id}/messages", params=params, headers=token(user_id)
    )


def category_messages_data(
    app: ChatTestApp, user_id: str, category_id: str, **params: Any
) -> dict[str, Any]:
    response = category_messages(app, user_id, category_id, **params)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def category_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM message_categories")).scalar_one()


def category_mark_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM message_category_marks")
        ).scalar_one()


def message_rows(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM messages")).scalar_one()
