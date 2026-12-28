"""Mensagem editada continua fixada, favorita e categorizada, com o texto novo (SPEC-034,
T069; caso de borda "editada"; pesquisa R9).

A edicao da SPEC-031 troca `body` e marca `editedAt` na propria linha de `messages`: a
fixacao, a favorita e a marcacao continuam, e todas as leituras desta spec trazem o texto
atual, sem as versoes anteriores (DEC-004 q3).

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_edit import edit
from chat_pins import conversation, pin, send
from chat_realtime import create_group
from chat_saved import (
    category_messages_data,
    conversation_messages,
    favorite,
    favorites_data,
    new_category,
    set_categories,
)
from sqlalchemy import Engine

pytestmark = requires_postgres

NEW_BODY = "Check-in às 15h pela entrada principal"


def test_editada_continua_fixada_favorita_e_categorizada_com_o_texto_novo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(chat_app, group_id, "u-2", body="Check-in às 14h")["id"]
    assert pin(chat_app, group_id, message_id, "dono").status_code == 200
    assert favorite(chat_app, group_id, message_id, "u-2").status_code == 204
    category_id = new_category(chat_app, "u-2", "Hóspedes VIP")
    assert set_categories(chat_app, group_id, message_id, "u-2", [category_id]).status_code == 204

    response = edit(chat_app, group_id, message_id, "u-2", body=NEW_BODY)
    assert response.status_code == 200, response.text

    [pinned] = conversation(chat_app, group_id, "u-2")["pinnedMessages"]
    [favorite_item] = favorites_data(chat_app, "u-2")["items"]
    [category_item] = category_messages_data(chat_app, "u-2", category_id)["items"]
    for message in (pinned["message"], favorite_item["message"], category_item["message"]):
        assert message["id"] == message_id
        assert message["body"] == NEW_BODY
        assert "editedAt" in message
    assert favorite_item["message"]["viewerMarks"] == {
        "favorite": True,
        "categories": [{"id": category_id, "name": "Hóspedes VIP"}],
    }

    listed = conversation_messages(chat_app, group_id, "u-2")
    assert listed.status_code == 200, listed.text
    [item] = listed.json()["data"]["items"]
    assert item["body"] == NEW_BODY
    assert item["viewerMarks"]["favorite"] is True
    assert [ref["id"] for ref in item["viewerMarks"]["categories"]] == [category_id]
