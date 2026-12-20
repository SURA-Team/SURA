"""Isolamento das favoritas e das categorias entre as pessoas (SPEC-034, T039 e T057;
cenarios 2.2 e 3.1, SC-002).

Com a favorita de A, nenhuma resposta a B traz a marcacao de A (`listConversationMessages`
e `listFavoriteMessages`), e nenhum evento sai para os participantes conectados. B nao
lista, nao renomeia, nao exclui e nao usa a categoria de A: a resposta e a da categoria
inexistente. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_pins import assert_error, send
from chat_realtime import connect, create_group, receive_json_within, wait_listening
from chat_saved import (
    categories_data,
    category_messages,
    category_messages_data,
    conversation_messages,
    delete_category,
    favorite,
    favorites_data,
    new_category,
    rename_category,
    set_categories,
    unfavorite,
)
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    for user_id in ("u-a", "u-b"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "u-a", "u-b")
    return group_id, send(chat_app, group_id, "u-b", body="Telefone do fornecedor")["id"]


def test_cenario_2_2_respostas_a_b_nao_trazem_a_favorita_de_a(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    assert favorite(chat_app, group_id, message_id, "u-a").status_code == 204

    response = conversation_messages(chat_app, group_id, "u-b")
    assert response.status_code == 200, response.text
    [message] = response.json()["data"]["items"]
    assert_openapi_schema(message, "Message")
    assert message["viewerMarks"] == {"favorite": False, "categories": []}

    data = favorites_data(chat_app, "u-b")
    assert (data["items"], data["totalCount"]) == ([], 0)

    # A, que favoritou, ve a propria marcacao.
    [own] = conversation_messages(chat_app, group_id, "u-a").json()["data"]["items"]
    assert own["viewerMarks"]["favorite"] is True
    assert favorites_data(chat_app, "u-a")["totalCount"] == 1


def test_desfavoritar_de_b_nao_tira_a_favorita_de_a(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    favorite(chat_app, group_id, message_id, "u-a")

    assert unfavorite(chat_app, group_id, message_id, "u-b").status_code == 204

    assert favorites_data(chat_app, "u-a")["totalCount"] == 1


@pytest.fixture
def realtime_chat(clean_engine: Engine) -> Iterator[ChatTestApp]:
    app = build_chat_app(clean_engine, realtime=True, database_url=postgres_url())
    with app.client:
        wait_listening(app)
        yield app


def test_favoritar_e_desfavoritar_nao_enviam_evento(
    realtime_chat: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(realtime_chat, clean_engine)

    with connect(realtime_chat, "u-a") as own, connect(realtime_chat, "u-b") as other:
        assert favorite(realtime_chat, group_id, message_id, "u-a").status_code == 204
        assert unfavorite(realtime_chat, group_id, message_id, "u-a").status_code == 204
        # Nada chegou antes do `pong`: nem aos aparelhos de A, nem aos de B (N4).
        for websocket in (own, other):
            websocket.send_json({"action": "ping"})
            assert receive_json_within(websocket) == {"type": "pong"}


def test_cenario_3_1_b_nao_lista_nem_ve_as_marcacoes_da_categoria_de_a(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    category_id = new_category(chat_app, "u-a", "Fornecedores")
    assert set_categories(chat_app, group_id, message_id, "u-a", [category_id]).status_code == 204

    assert categories_data(chat_app, "u-b")["items"] == []
    [message] = conversation_messages(chat_app, group_id, "u-b").json()["data"]["items"]
    assert message["viewerMarks"] == {"favorite": False, "categories": []}

    # A ve a propria categoria e a marcacao.
    [own] = conversation_messages(chat_app, group_id, "u-a").json()["data"]["items"]
    assert own["viewerMarks"]["categories"] == [{"id": category_id, "name": "Fornecedores"}]


def test_b_nao_renomeia_exclui_lista_nem_usa_a_categoria_de_a(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    category_id = new_category(chat_app, "u-a", "Fornecedores")
    set_categories(chat_app, group_id, message_id, "u-a", [category_id])
    missing = str(uuid.uuid4())

    bodies: dict[str, list] = {}
    for target in (category_id, missing):
        responses = (
            rename_category(chat_app, "u-b", target, "Outro nome"),
            delete_category(chat_app, "u-b", target),
            category_messages(chat_app, "u-b", target),
            set_categories(chat_app, group_id, message_id, "u-b", [target]),
        )
        for response in responses:
            assert_error(response, 404, "MESSAGE_CATEGORY_NOT_FOUND")
            assert_openapi_schema(response.json(), "Error")
        bodies[target] = [response.json() for response in responses]
    # A categoria de A responde exatamente como a inexistente.
    assert bodies[category_id] == bodies[missing]

    # A categoria e a marcacao de A ficaram como estavam.
    [category] = categories_data(chat_app, "u-a")["items"]
    assert (category["name"], category["messagesCount"]) == ("Fornecedores", 1)
    assert category_messages_data(chat_app, "u-a", category_id)["totalCount"] == 1


def test_categorizar_de_b_nao_mexe_nas_marcacoes_de_a(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(chat_app, clean_engine)
    of_a = new_category(chat_app, "u-a", "Fornecedores")
    of_b = new_category(chat_app, "u-b", "Fornecedores")
    set_categories(chat_app, group_id, message_id, "u-a", [of_a])

    assert set_categories(chat_app, group_id, message_id, "u-b", [of_b]).status_code == 204
    assert set_categories(chat_app, group_id, message_id, "u-b", []).status_code == 204

    assert category_messages_data(chat_app, "u-a", of_a)["totalCount"] == 1
    assert category_messages_data(chat_app, "u-b", of_b)["totalCount"] == 0


def test_categorias_nao_enviam_evento(
    realtime_chat: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, message_id = _group(realtime_chat, clean_engine)

    with connect(realtime_chat, "u-a") as own, connect(realtime_chat, "u-b") as other:
        category_id = new_category(realtime_chat, "u-a", "Fornecedores")
        assert (
            set_categories(realtime_chat, group_id, message_id, "u-a", [category_id]).status_code
            == 204
        )
        assert rename_category(realtime_chat, "u-a", category_id, "Contatos").status_code == 200
        assert delete_category(realtime_chat, "u-a", category_id).status_code == 204
        # Nada chegou antes do `pong` (N4).
        for websocket in (own, other):
            websocket.send_json({"action": "ping"})
            assert receive_json_within(websocket) == {"type": "pong"}
