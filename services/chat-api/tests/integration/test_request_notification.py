"""Aviso da solicitação de conversa (SPEC-028, T035; cenários 4.1 e 4.2; pesquisa R5).

- três mensagens numa solicitação nova publicam um aviso só, `chat.request`, sem
  `params` e mesmo com a conversa silenciada por quem recebe;
- na solicitação arquivada, nenhum aviso;
- depois do aceite, a conversa 1 pra 1 volta à mensagem comum.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_notifications import BASE, archive_request, mute, open_direct, send

pytestmark = requires_postgres


@pytest.fixture
def app(chat_app: ChatTestApp) -> ChatTestApp:
    chat_app.users.put("u-1", name="Ana")
    chat_app.users.put("u-2", name="Bruno")
    return chat_app


def _types(app: ChatTestApp) -> list[str]:
    return [event.type for event in app.notifications.published]


def test_tres_mensagens_numa_solicitacao_nova_publicam_um_aviso(app: ChatTestApp) -> None:
    conversation_id = open_direct(app, "u-1", "u-2")
    assert mute(app, conversation_id, "u-2", "always").status_code == 200

    messages = [send(app, conversation_id, "u-1") for _ in range(3)]

    [event] = app.notifications.published
    assert event.type == "chat.request"
    assert event.event_key == f"{messages[0]['id']}:chat.request:1"
    assert event.group_key == messages[0]["id"]
    assert event.item_id == conversation_id
    assert [r.user_id for r in event.recipients] == ["u-2"]
    assert event.recipients[0].pending_count is None
    assert dict(event.params) == {}


def test_solicitacao_arquivada_nao_publica(app: ChatTestApp) -> None:
    conversation_id = open_direct(app, "u-1", "u-2")
    send(app, conversation_id, "u-1")
    archive_request(app, conversation_id, "u-2")

    send(app, conversation_id, "u-1")
    send(app, conversation_id, "u-1")

    assert _types(app) == ["chat.request"]


def test_depois_do_aceite_vale_a_mensagem_comum(app: ChatTestApp) -> None:
    conversation_id = open_direct(app, "u-1", "u-2")
    send(app, conversation_id, "u-1")
    accepted = app.client.post(
        f"{BASE}/conversation-requests/{conversation_id}/accept", headers=token("u-2")
    )
    assert accepted.status_code in (200, 204), accepted.text

    send(app, conversation_id, "u-1")

    assert _types(app) == ["chat.request", "chat.message"]
    last = app.notifications.published[-1]
    assert dict(last.params) == {"conversationType": "direct"}
    assert last.recipients[0].pending_count == 2
