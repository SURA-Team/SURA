"""`favoriteMessage`, `unfavoriteMessage` e `listFavoriteMessages` contra o Contrato
OpenAPI de Chat (SPEC-034, T038; cenarios 2.1 e 2.4).

Favoritar e desfavoritar respondem 204, tambem na repeticao; a conversa que a pessoa nao
ve e a mensagem que ela nao le respondem 404, sem gravar nada. A pagina traz
`message.viewerMarks`, `conversation`, `nextCursor` e `totalCount`. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import add_member, create_group
from chat_saved import (
    FAVORITES,
    favorite,
    favorite_rows,
    favorites_data,
    list_favorites,
    unfavorite,
)
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

DIRECT = "/api/v1/chat/direct-conversations"


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, list[str]]:
    """Grupo do `dono` com `u-2`, e duas mensagens: uma do dono e uma de `u-2`."""

    for user_id in ("dono", "u-2", "u-9"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2", name="Recepção")
    ids = [
        send(chat_app, group_id, "dono", body="Escala da semana")["id"],
        send(chat_app, group_id, "u-2", body="Telefone do fornecedor")["id"],
    ]
    return group_id, ids


def _page(response: Any) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    body = response.json()
    data = body["data"]
    # O `jsonschema` nao entende o `nullable: true` do OpenAPI 3.0: a ultima pagina e
    # conferida com um cursor no lugar do `null`.
    checked = {**body, "data": {**data, "nextCursor": data["nextCursor"] or "fim"}}
    assert_openapi_schema(checked, "SavedMessagePage")
    return data


def test_cenario_2_1_favoritar_responde_204_e_aparece_na_lista(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    response = favorite(chat_app, group_id, ids[1], "dono")

    assert response.status_code == 204
    assert response.content == b""
    data = _page(list_favorites(chat_app, "dono"))
    [item] = data["items"]
    assert item["message"]["id"] == ids[1]
    assert item["message"]["viewerMarks"] == {"favorite": True, "categories": []}
    assert item["conversation"] == {"id": group_id, "type": "group", "name": "Recepção"}
    assert data["nextCursor"] is None
    assert data["totalCount"] == 1
    # A mensagem de outro autor vem sem `clientMessageId`.
    assert "clientMessageId" not in item["message"]


def test_favoritar_de_novo_responde_204_sem_duplicar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    assert favorite(chat_app, group_id, ids[0], "u-2").status_code == 204
    assert favorite(chat_app, group_id, ids[0], "u-2").status_code == 204

    assert favorite_rows(clean_engine) == 1
    assert favorites_data(chat_app, "u-2")["totalCount"] == 1


def test_a_propria_mensagem_vem_com_client_message_id(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    favorite(chat_app, group_id, ids[0], "dono")

    [item] = _page(list_favorites(chat_app, "dono"))["items"]

    assert "clientMessageId" in item["message"]


def test_cenario_2_4_desfavoritar_tira_da_lista_e_repetir_responde_204(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    favorite(chat_app, group_id, ids[0], "dono")

    first = unfavorite(chat_app, group_id, ids[0], "dono")
    again = unfavorite(chat_app, group_id, ids[0], "dono")

    assert (first.status_code, again.status_code) == (204, 204)
    assert first.content == b""
    data = _page(list_favorites(chat_app, "dono"))
    assert (data["items"], data["totalCount"], data["nextCursor"]) == ([], 0, None)


@pytest.mark.parametrize(
    ("conversation_id", "message_id"),
    [
        ("conv-inexistente", str(uuid.uuid4())),
        (str(uuid.uuid4()), "msg-1"),
    ],
)
def test_desfavoritar_sem_marcacao_nao_revela_nada(
    chat_app: ChatTestApp, conversation_id: str, message_id: str
) -> None:
    assert unfavorite(chat_app, conversation_id, message_id, "u-9").status_code == 204


def test_conversa_que_a_pessoa_nao_ve_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)

    for conversation_id, user_id in (
        (group_id, "u-9"),  # nunca participou
        (str(uuid.uuid4()), "dono"),  # inexistente
        ("conv-1", "dono"),  # identificador que nao e da conversa
    ):
        response = favorite(chat_app, conversation_id, ids[0], user_id)
        error = assert_error(response, 404, "CONVERSATION_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")
        assert "requiredPermission" not in error
    assert favorite_rows(clean_engine) == 0


def test_mensagem_que_a_pessoa_nao_le_responde_404(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    other_group = create_group(clean_engine, "dono", "u-2")
    elsewhere = send(chat_app, other_group, "dono")["id"]
    chat_app.users.put("u-3")
    add_member(clean_engine, group_id, "u-3")

    for message_id, user_id in (
        (str(uuid.uuid4()), "dono"),  # inexistente
        ("msg-1", "dono"),  # identificador que nao e de mensagem
        (elsewhere, "dono"),  # de outra conversa
        (ids[0], "u-3"),  # anterior a entrada (DEC-017 q3)
    ):
        response = favorite(chat_app, group_id, message_id, user_id)
        assert_error(response, 404, "MESSAGE_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")
    assert favorite_rows(clean_engine) == 0


def test_pagina_com_conversa_1_pra_1_e_cursor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    chat_app.users.put("dono", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    opened = chat_app.client.post(DIRECT, json={"userId": "u-2"}, headers=token("dono"))
    assert opened.status_code in (200, 201), opened.text
    direct_id = opened.json()["data"]["id"]
    direct_message = send(chat_app, direct_id, "u-2", body="Fornecedor: 3333-0000")["id"]
    for conversation_id, message_id in (
        (group_id, ids[0]),
        (group_id, ids[1]),
        (direct_id, direct_message),
    ):
        assert favorite(chat_app, conversation_id, message_id, "dono").status_code == 204

    first = _page(list_favorites(chat_app, "dono", limit=2))
    second = _page(list_favorites(chat_app, "dono", limit=2, cursor=first["nextCursor"]))

    assert [item["message"]["id"] for item in first["items"]] == [direct_message, ids[1]]
    assert [item["message"]["id"] for item in second["items"]] == [ids[0]]
    assert first["nextCursor"] is not None and second["nextCursor"] is None
    assert first["totalCount"] == second["totalCount"] == 3
    direct = first["items"][0]["conversation"]
    assert direct["type"] == "direct"
    assert direct["counterpart"]["id"] == "u-2"
    assert direct["counterpart"]["name"] == "Bruno Costa"
    assert first["items"][0]["message"]["author"]["name"] == "Bruno Costa"


@pytest.mark.parametrize(
    "params",
    [
        {"limit": "0"},
        {"limit": "101"},
        {"cursor": "nao-e-cursor"},
        {"pagina": "1"},
    ],
)
def test_consulta_fora_do_contrato_responde_400(
    chat_app: ChatTestApp, params: dict[str, str]
) -> None:
    response = chat_app.client.get(FAVORITES, params=params, headers=token("dono"))

    assert_error(response, 400, "VALIDATION_ERROR")
    assert_openapi_schema(response.json(), "Error")


def test_cursor_de_outro_limit_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, ids = _group(chat_app, clean_engine)
    for message_id in ids:
        favorite(chat_app, group_id, message_id, "dono")
    cursor = favorites_data(chat_app, "dono", limit=1)["nextCursor"]

    response = list_favorites(chat_app, "dono", limit=2, cursor=cursor)

    assert_error(response, 400, "VALIDATION_ERROR")


def test_sem_token_responde_401(chat_app: ChatTestApp) -> None:
    conversation_id, message_id = str(uuid.uuid4()), str(uuid.uuid4())
    path = f"/api/v1/chat/conversations/{conversation_id}/messages/{message_id}/favorite"

    for response in (
        chat_app.client.put(path),
        chat_app.client.delete(path),
        chat_app.client.get(FAVORITES),
    ):
        assert response.status_code == 401
