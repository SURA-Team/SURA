"""Apoio dos testes da busca no historico (SPEC-033)."""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

BASE = "/api/v1/chat"
SEARCH_MESSAGES = f"{BASE}/search/messages"
SEARCH_PEOPLE = f"{BASE}/search/people"
CONVERSATIONS = f"{BASE}/conversations"


def search(app: ChatTestApp, user_id: str, **params: Any) -> Any:
    return app.client.get(SEARCH_MESSAGES, params=params, headers=token(user_id))


def search_data(app: ChatTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    """A pagina de `searchMessages`, conferida contra `MessageSearchPage`."""

    response = search(app, user_id, **params)
    assert response.status_code == 200, response.text
    body = response.json()
    data = body["data"]
    # O `jsonschema` nao entende o `nullable: true` do OpenAPI 3.0: a ultima pagina e
    # conferida com um cursor no lugar do `null`.
    checked = {**body, "data": {**data, "nextCursor": data["nextCursor"] or "fim"}}
    assert_openapi_schema(checked, "MessageSearchPage")
    return data


def found_ids(app: ChatTestApp, user_id: str, **params: Any) -> list[str]:
    return [item["message"]["id"] for item in search_data(app, user_id, **params)["items"]]


def all_found_ids(app: ChatTestApp, user_id: str, limit: int = 2, **params: Any) -> list[str]:
    """Todas as paginas, seguindo o cursor."""

    ids: list[str] = []
    cursor: str | None = None
    while True:
        query = {**params, "limit": limit}
        if cursor is not None:
            query["cursor"] = cursor
        data = search_data(app, user_id, **query)
        ids.extend(item["message"]["id"] for item in data["items"])
        cursor = data["nextCursor"]
        if cursor is None:
            return ids


def people(app: ChatTestApp, user_id: str, **params: Any) -> Any:
    return app.client.get(SEARCH_PEOPLE, params=params, headers=token(user_id))


def people_data(app: ChatTestApp, user_id: str, **params: Any) -> dict[str, Any]:
    response = people(app, user_id, **params)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    for item in data["items"]:
        assert_openapi_schema(item, "ChatProfile")
    return data


def send(app: ChatTestApp, conversation_id: str, user_id: str, body: str) -> dict[str, Any]:
    response = app.client.post(
        f"{CONVERSATIONS}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def create_group_api(app: ChatTestApp, owner: str, *members: str, name: str = "Turno") -> str:
    for user_id in (owner, *members):
        if user_id not in app.users.entries:
            app.users.put(user_id)
    response = app.client.post(
        f"{BASE}/groups",
        json={"name": name, "participantIds": list(members)},
        headers=token(owner),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def remove(app: ChatTestApp, group_id: str, owner: str, target: str) -> None:
    response = app.client.delete(
        f"{CONVERSATIONS}/{group_id}/participants/{target}", headers=token(owner)
    )
    assert response.status_code == 204, response.text


def add(app: ChatTestApp, group_id: str, owner: str, target: str) -> None:
    if target not in app.users.entries:
        app.users.put(target)
    response = app.client.post(
        f"{CONVERSATIONS}/{group_id}/participants",
        json={"userIds": [target]},
        headers=token(owner),
    )
    assert response.status_code in (200, 201, 204), response.text


def leave(app: ChatTestApp, conversation_id: str, user_id: str) -> None:
    response = app.client.post(f"{CONVERSATIONS}/{conversation_id}/leave", headers=token(user_id))
    assert response.status_code == 204, response.text


def readable_ids(app: ChatTestApp, conversation_id: str, user_id: str) -> set[str] | None:
    """Tudo o que `listConversationMessages` devolve a pessoa; `None` no 404."""

    ids: set[str] = set()
    after = 0
    while True:
        response = app.client.get(
            f"{CONVERSATIONS}/{conversation_id}/messages",
            params={"afterSeq": after, "limit": 100},
            headers=token(user_id),
        )
        if response.status_code == 404:
            return None
        assert response.status_code == 200, response.text
        data = response.json()["data"]
        items = [item for item in data["items"] if "deletion" not in item]
        ids.update(item["id"] for item in items)
        if not data["items"] or not data["hasMoreAfter"]:
            return ids
        after = data["items"][-1]["seq"]


def set_created_at(engine: Engine, message_id: str, at: Any) -> None:
    with engine.begin() as connection:
        connection.execute(
            text("UPDATE messages SET created_at = :at WHERE id = :id"),
            {"at": at, "id": message_id},
        )


def search_text_of(engine: Engine, message_id: str) -> str | None:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT search_text FROM messages WHERE id = :id"), {"id": message_id}
        ).scalar_one()
