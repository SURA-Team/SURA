"""A resposta em thread fica fora da previa e do `hasUnread` da conversa, e a raiz excluida
mantem a thread aberta (SPEC-030, T048; plano, N7; pesquisa R5). Rodam com
`CHAT_TEST_POSTGRES_URL`.

O contador de nao lidas do icone e da SPEC-028, ainda sem merge: a condicao
`thread_root_id IS NULL` nele e a proposta do T056.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import send
from chat_realtime import create_group
from chat_receipts import mark_read
from chat_threads import delete_message, list_items, send_reply, sent, thread_of
from sqlalchemy import Engine

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"


def _summary(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(LIST, headers=token(user_id))
    assert response.status_code == 200, response.text
    return next(i for i in response.json()["data"]["items"] if i["id"] == conversation_id)


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("dono", "u-ana"):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", "u-ana")


def test_resposta_em_thread_nao_entra_na_previa_nem_no_has_unread(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    root = send(chat_app, group_id, "u-ana", body="Raiz")
    mark_read(chat_app, group_id, "u-ana", root["seq"])

    sent(send_reply(chat_app, group_id, "dono", "Na thread", thread_root=root["id"]))

    summary = _summary(chat_app, group_id, "u-ana")
    assert summary["lastMessage"]["seq"] == root["seq"]
    assert summary["hasUnread"] is False


def test_raiz_excluida_mantem_a_thread_aberta(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    root = send(chat_app, group_id, "u-ana", body="Raiz")
    reply = sent(send_reply(chat_app, group_id, "dono", "Resposta", thread_root=root["id"]))

    delete_message(chat_app, group_id, root["id"], "u-ana")

    page = thread_of(chat_app, group_id, root["id"], "dono")
    assert page.status_code == 200, page.text
    data = page.json()["data"]
    assert "deletion" in data["root"] and "body" not in data["root"]
    assert [item["id"] for item in data["items"]] == [reply["id"]]
    # A raiz excluida segue a lista fechada: sem `thread` (contrato, `Message`).
    root_item = next(i for i in list_items(chat_app, group_id, "dono") if i["id"] == root["id"])
    assert "thread" not in root_item
