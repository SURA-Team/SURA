"""Busca no historico e Solicitacoes (SPEC-033, T026; cenarios 2.5 e 2.6; DEC-015 q3).

- 2.5: a conversa 1 pra 1 ainda em Solicitacoes de quem recebeu aparece na busca dele,
  com `requestStatus` `pending`, e em Arquivadas, com `archived`; buscar e abrir o
  resultado (a janela pelo `aroundSeq`) nao aceita a solicitacao. Para quem enviou, a
  conversa e aceita e vem sem marca.
- 2.6: a solicitacao excluida por quem recebeu sai da busca dele, por palavra e pelos
  filtros, e continua na de quem enviou.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_search import BASE, found_ids, search_data, send
from sqlalchemy import Engine, text

pytestmark = requires_postgres

REQUESTS = f"{BASE}/conversation-requests"


def _direct_request(chat_app: ChatTestApp) -> tuple[str, dict[str, Any]]:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": "u-2"}, headers=token("u-1")
    )
    assert response.status_code in (200, 201), response.text
    conversation_id = response.json()["data"]["id"]
    sent = send(chat_app, conversation_id, "u-1", "Oi, a chave do deposito esta comigo")
    return conversation_id, sent


def _status(engine: Engine, conversation_id: str, user_id: str) -> str | None:
    with engine.connect() as connection:
        return connection.execute(
            text(
                "SELECT request_status FROM conversation_participants"
                " WHERE conversation_id = :c AND user_id = :u AND left_at IS NULL"
            ),
            {"c": conversation_id, "u": user_id},
        ).scalar_one()


def _act(chat_app: ChatTestApp, conversation_id: str, action: str) -> None:
    if action == "delete":
        response = chat_app.client.delete(f"{REQUESTS}/{conversation_id}", headers=token("u-2"))
    else:
        response = chat_app.client.post(
            f"{REQUESTS}/{conversation_id}/{action}", headers=token("u-2")
        )
    assert response.status_code in (200, 204), response.text


def test_cenario_2_5_solicitacao_pendente_aparece_marcada_e_abrir_nao_aceita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _direct_request(chat_app)
    assert _status(clean_engine, conversation_id, "u-2") == "pending"

    [item] = search_data(chat_app, "u-2", q="deposito")["items"]
    assert item["message"]["id"] == sent["id"]
    assert item["requestStatus"] == "pending"
    assert item["conversation"]["type"] == "direct"
    assert item["conversation"]["counterpart"]["id"] == "u-1"

    # Abrir o resultado: a janela da conversa no `seq` da mensagem (SPEC-026).
    window = chat_app.client.get(
        f"{BASE}/conversations/{conversation_id}/messages",
        params={"aroundSeq": item["message"]["seq"]},
        headers=token("u-2"),
    )
    assert window.status_code == 200, window.text
    assert _status(clean_engine, conversation_id, "u-2") == "pending"

    # Para quem enviou, a conversa e aceita: sem marca.
    [own] = search_data(chat_app, "u-1", q="deposito")["items"]
    assert "requestStatus" not in own


def test_cenario_2_5_solicitacao_arquivada_aparece_como_archived(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, _ = _direct_request(chat_app)
    _act(chat_app, conversation_id, "archive")

    [item] = search_data(chat_app, "u-2", q="chave")["items"]
    assert item["requestStatus"] == "archived"
    assert _status(clean_engine, conversation_id, "u-2") == "archived"


def test_solicitacao_aceita_aparece_sem_marca(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, _ = _direct_request(chat_app)
    _act(chat_app, conversation_id, "accept")

    [item] = search_data(chat_app, "u-2", q="chave")["items"]
    assert "requestStatus" not in item


def test_cenario_2_6_solicitacao_excluida_nao_aparece_para_quem_excluiu(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id, sent = _direct_request(chat_app)
    _act(chat_app, conversation_id, "delete")

    assert found_ids(chat_app, "u-2", q="deposito") == []
    assert found_ids(chat_app, "u-2", conversationId=conversation_id) == []
    assert found_ids(chat_app, "u-2", senderId="u-1") == []
    # Quem enviou continua achando a propria mensagem.
    assert found_ids(chat_app, "u-1", q="deposito") == [sent["id"]]
