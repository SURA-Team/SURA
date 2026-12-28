"""Contrato da mensagem excluida com previa de link (SPEC-032, T074; pesquisa R10).

A mensagem excluida sai pela lista fechada de campos da SPEC-031, e `linkPreview` nao esta
nela: nem a resposta de `deleteMessage`, nem o `message.updated`, nem a lista de mensagens
levam a previa. `getLinkPreviewImage` responde 404 `LINK_PREVIEW_NOT_FOUND` para a previa
da mensagem excluida, a mesma resposta dos outros casos sem imagem (ADR-019), mesmo com a
imagem ja no cache. A linha da previa fica no banco ate o expurgo da mensagem (ADR-059).
A busca da imagem e um duble: nada sai para a rede. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import delete, requires_edit_core
from chat_realtime import connect, create_group, receive_json_within
from contract_schemas import assert_asyncapi_schema, assert_openapi_schema
from link_preview_fakes import (
    PAGE_WITH_DATA,
    LinkPreviewFakes,
    install_link_preview_fakes,
    png_bytes,
)
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]

BASE = "/api/v1/chat/conversations"
LINK_PREVIEWS = "/api/v1/chat/link-previews"
IMAGE = "/api/v1/chat/link-previews/{}/image"
URL = "https://exemplo.com.br/escala"
# Os campos da mensagem excluida (lista fechada da SPEC-031, pesquisa R1), com
# `clientMessageId` so para o autor.
DELETED_FIELDS = {"id", "conversationId", "seq", "author", "kind", "createdAt", "deletion"}


def _install(app: ChatTestApp) -> LinkPreviewFakes:
    fakes = install_link_preview_fakes(app.client.app)
    fakes.pages.pages[URL] = PAGE_WITH_DATA
    assert PAGE_WITH_DATA.image_url is not None
    fakes.images.images[PAGE_WITH_DATA.image_url] = png_bytes()
    app.users.put("u-1", name="Ana Souza")
    app.users.put("u-2", name="Bruno Costa")
    return fakes


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    _install(chat_app)
    return chat_app


def _send_with_preview(app: ChatTestApp, conversation_id: str) -> tuple[dict[str, Any], str]:
    created = app.client.post(LINK_PREVIEWS, json={"url": URL}, headers=token("u-1"))
    assert created.status_code == 200, created.text
    preview_id = created.json()["data"]["preview"]["id"]
    response = app.client.post(
        f"{BASE}/{conversation_id}/messages",
        json={
            "clientMessageId": str(uuid.uuid4()),
            "body": f"Escala: {URL}",
            "linkPreviewId": preview_id,
        },
        headers=token("u-1"),
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["linkPreview"]["id"] == preview_id
    return data, preview_id


def _image(app: ChatTestApp, preview_id: str, user_id: str) -> Any:
    return app.client.get(IMAGE.format(preview_id), headers=token(user_id))


def _assert_not_found(response: Any) -> None:
    assert response.status_code == 404
    payload = response.json()
    assert payload["error"]["code"] == "LINK_PREVIEW_NOT_FOUND"
    assert_openapi_schema(payload, "Error")


def test_resposta_da_exclusao_e_lista_sem_link_preview(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent, preview_id = _send_with_preview(app, conversation_id)

    response = delete(app, conversation_id, sent["id"], "u-1")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert_openapi_schema(data, "Message")
    assert "linkPreview" not in data
    assert set(data) == DELETED_FIELDS | {"clientMessageId"}

    listed = app.client.get(f"{BASE}/{conversation_id}/messages", headers=token("u-2"))
    assert listed.status_code == 200
    [item] = [m for m in listed.json()["data"]["items"] if m["id"] == sent["id"]]
    assert "linkPreview" not in item
    assert set(item) == DELETED_FIELDS

    # A linha continua ligada a mensagem ate o expurgo (ADR-059, itens 3 e 5).
    with clean_engine.connect() as connection:
        message_id = connection.execute(
            text("SELECT message_id FROM link_previews WHERE id = :id"),
            {"id": uuid.UUID(preview_id)},
        ).scalar_one()
    assert str(message_id) == sent["id"]


def test_imagem_da_mensagem_excluida_responde_404(
    app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent, preview_id = _send_with_preview(app, conversation_id)
    # Antes da exclusao, os dois participantes veem a imagem (e ela entra no cache).
    for user_id in ("u-1", "u-2"):
        assert _image(app, preview_id, user_id).status_code == 200

    assert delete(app, conversation_id, sent["id"], "u-1").status_code == 200

    for user_id in ("u-1", "u-2"):
        _assert_not_found(_image(app, preview_id, user_id))


def test_message_updated_da_exclusao_sem_link_preview(
    realtime_app: ChatTestApp, clean_engine: Engine
) -> None:
    _install(realtime_app)
    conversation_id = create_group(clean_engine, "u-1", "u-2")

    with connect(realtime_app, "u-1") as author, connect(realtime_app, "u-2") as member:
        sent, _preview_id = _send_with_preview(realtime_app, conversation_id)
        for websocket in (author, member):
            assert receive_json_within(websocket)["type"] == "message.created"

        assert delete(realtime_app, conversation_id, sent["id"], "u-1").status_code == 200

        for websocket, expected in (
            (author, DELETED_FIELDS | {"clientMessageId"}),
            (member, DELETED_FIELDS),
        ):
            event = receive_json_within(websocket)
            assert event["type"] == "message.updated"
            assert_asyncapi_schema(event, "MessageUpdatedEvent")
            message = event["data"]["message"]
            assert "linkPreview" not in message
            assert set(message) == expected
