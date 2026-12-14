"""Isolamento das favoritas entre as pessoas (SPEC-034, T039; cenario 2.2, SC-002).

Com a favorita de A, nenhuma resposta a B traz a marcacao de A (`listConversationMessages`
e `listFavoriteMessages`), e nenhum evento sai para os participantes conectados. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from chat_app import ChatTestApp, build_chat_app
from chat_database import postgres_url, requires_postgres
from chat_pins import send
from chat_realtime import connect, create_group, receive_json_within, wait_listening
from chat_saved import conversation_messages, favorite, favorites_data, unfavorite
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
