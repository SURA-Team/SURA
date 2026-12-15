"""Recuperacao depois de um periodo sem conexao (SPEC-024, T057; cenario 3.4, FR-007).

Com o aparelho desconectado, 20 mensagens enviadas por outros voltam por
`listConversationMessages` com `afterSeq`, na ordem, e `listConversations` traz `lastSeq`
e `hasUnread` atualizados. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from sqlalchemy import Engine

pytestmark = requires_postgres

BASE = "/api/v1/chat/conversations"


def test_vinte_mensagens_do_intervalo_voltam_na_ordem(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("u-1", "u-2", "u-3"):
        chat_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2", "u-3")
    # O aparelho de u-1 viu ate o `seq` 0 e ficou sem conexao.
    for index in range(20):
        author = "u-2" if index % 2 == 0 else "u-3"
        response = chat_app.client.post(
            f"{BASE}/{conversation_id}/messages",
            json={"clientMessageId": str(uuid.uuid4()), "body": f"m{index + 1}"},
            headers=token(author),
        )
        assert response.status_code == 201

    everything = chat_app.client.get(
        f"{BASE}/{conversation_id}/messages", params={"afterSeq": 0}, headers=token("u-1")
    ).json()["data"]
    second_half = chat_app.client.get(
        f"{BASE}/{conversation_id}/messages",
        params={"afterSeq": 10, "limit": 5},
        headers=token("u-1"),
    ).json()["data"]
    items = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"]

    assert [m["seq"] for m in everything["items"]] == list(range(1, 21))
    assert [m["body"] for m in everything["items"]] == [f"m{i}" for i in range(1, 21)]
    assert everything["hasMore"] is False
    assert [m["seq"] for m in second_half["items"]] == [11, 12, 13, 14, 15]
    assert second_half["hasMore"] is True
    [summary] = [item for item in items if item["id"] == conversation_id]
    assert summary["lastSeq"] == 20
    assert summary["hasUnread"] is True
    assert summary["lastMessage"]["seq"] == 20
    # A conversa com mensagem nova sobe ao topo da lista.
    assert items[0]["id"] == conversation_id
