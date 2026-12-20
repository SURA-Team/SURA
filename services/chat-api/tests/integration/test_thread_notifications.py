"""Resposta em thread no aviso e no contador da SPEC-028 (SPEC-030, N7; pesquisa R5).

- o aviso da resposta em thread vai só à plateia: o autor da raiz, quem já respondeu e os
  mencionados; o @todos na thread chama todos (decisão da Bianca, 2026-12-19);
- a resposta em thread não conta no `unreadCount` da lista e do detalhe, no total de
  não lidas nem no `pendingCount` do aviso.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_mentions import everyone_mention, user_mention
from chat_notifications import detail, list_item, send, unread_total
from chat_realtime import create_group
from chat_threads import send_reply, sent
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    for user_id, name in (("dono", "Dono"), ("u-ana", "Ana"), ("u-bia", "Bia"), ("u-caio", "Caio")):
        chat_app.users.put(user_id, name=name)
    return chat_app


def _group(engine: Engine) -> str:
    return create_group(engine, "dono", "u-ana", "u-bia", "u-caio")


def _last(app: ChatTestApp) -> dict[str, list[str]]:
    """Os avisos do último envio, por tipo, com quem recebe."""

    published = app.notifications.published
    message_id = published[-1].event_key.split(":")[0]
    return {
        event.type: [r.user_id for r in event.recipients]
        for event in published
        if event.event_key.startswith(f"{message_id}:")
    }


def test_resposta_em_thread_avisa_so_a_plateia(app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(clean_engine)
    root = send(app, group_id, "u-ana", "Raiz")

    sent(send_reply(app, group_id, "u-bia", "Primeira", thread_root=root["id"]))
    assert _last(app) == {"chat.message": ["u-ana"]}

    body = "Segunda, @Caio"
    sent(
        send_reply(
            app,
            group_id,
            "dono",
            body,
            thread_root=root["id"],
            extra={"mentions": [user_mention(body, "Caio", "u-caio")]},
        )
    )
    assert _last(app) == {"chat.message": ["u-ana", "u-bia"], "chat.mention": ["u-caio"]}


def test_todos_na_thread_chama_todos(app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(clean_engine)
    root = send(app, group_id, "u-ana", "Raiz")

    body = "Atenção, @todos"
    sent(
        send_reply(
            app,
            group_id,
            "u-bia",
            body,
            thread_root=root["id"],
            extra={"mentions": [everyone_mention(body)]},
        )
    )

    assert _last(app) == {"chat.everyoneMention": ["dono", "u-ana", "u-caio"]}


def test_resposta_em_thread_fica_fora_do_contador(app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(clean_engine)
    root = send(app, group_id, "u-ana", "Raiz")
    for body in ("Uma", "Duas"):
        sent(send_reply(app, group_id, "dono", body, thread_root=root["id"]))
    send(app, group_id, "dono", "Na conversa")

    item = list_item(app, group_id, "u-bia")
    assert item is not None
    assert item["unreadCount"] == 2  # a raiz e a mensagem da conversa
    assert detail(app, group_id, "u-bia")["unreadCount"] == 2
    assert unread_total(app, "u-bia") == 2
    # Quem escreveu a raiz já a viu: só a mensagem da conversa.
    assert unread_total(app, "u-ana") == 1
    [message] = [e for e in app.notifications.published if e.type == "chat.message"][-1:]
    pending = {r.user_id: r.pending_count for r in message.recipients}
    assert pending["u-bia"] == 2
    assert pending["u-ana"] == 1
