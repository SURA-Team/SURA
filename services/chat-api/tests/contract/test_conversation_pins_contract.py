"""`getConversation` e `listConversations` com as fixadas (SPEC-034, T018).

Cenarios 1.1 e 1.9: `viewer.canPinMessages` na lista e no detalhe; `pinnedMessages` so no
detalhe, vazia sem fixadas, da fixada mais recente para a mais antiga e sem `expiresAt` em
`always`; o tipo da conversa, de que sai o texto do estado vazio. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_pins import BASE, MANAGE, conversation, pin, send
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_cenario_1_9_sem_fixadas_a_lista_vem_vazia_com_o_tipo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")

    response = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-2"))

    assert response.status_code == 200
    assert_openapi_schema(response.json(), "ConversationEnvelope")
    data = response.json()["data"]
    assert data["type"] == "group"
    assert data["pinnedMessages"] == []
    assert data["viewer"]["canPinMessages"] is False
    assert conversation(chat_app, group_id, "dono")["viewer"]["canPinMessages"] is True


def test_cenario_1_1_detalhe_traz_as_fixadas_na_ordem_e_com_prazo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    first = send(chat_app, group_id, "u-2", body="Primeira")["id"]
    second = send(chat_app, group_id, "dono", body="Segunda")["id"]
    assert pin(chat_app, group_id, first, "dono", duration="always").status_code == 200
    assert pin(chat_app, group_id, second, "dono", duration="oneDay").status_code == 200

    response = chat_app.client.get(f"{BASE}/{group_id}", headers=token("u-2"))

    assert_openapi_schema(response.json(), "ConversationEnvelope")
    pinned = response.json()["data"]["pinnedMessages"]
    assert [item["message"]["id"] for item in pinned] == [second, first]
    assert pinned[0]["duration"] == "oneDay" and "expiresAt" in pinned[0]
    assert pinned[1]["duration"] == "always" and "expiresAt" not in pinned[1]
    assert pinned[1]["message"]["body"] == "Primeira"
    assert pinned[1]["message"]["author"]["id"] == "u-2"
    for item in pinned:
        assert "clientMessageId" not in item["message"]


def test_lista_de_conversas_traz_can_pin_messages_sem_as_fixadas(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(chat_app, group_id, "u-2")["id"]
    assert pin(chat_app, group_id, message_id, "dono").status_code == 200

    for user_id, expected in (("dono", True), ("u-2", False)):
        response = chat_app.client.get(BASE, headers=token(user_id, MANAGE))
        assert response.status_code == 200
        items = {item["id"]: item for item in response.json()["data"]["items"]}
        for item in items.values():
            assert_openapi_schema(item, "ConversationSummary")
        assert items[group_id]["viewer"]["canPinMessages"] is expected
        assert "pinnedMessages" not in items[group_id]
        # Com a permissao, o canal geral fixa para os dois.
        general = next(i for i in items.values() if i.get("channelKind") == "general")
        assert general["viewer"]["canPinMessages"] is True
