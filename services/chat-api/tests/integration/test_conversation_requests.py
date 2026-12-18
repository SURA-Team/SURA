"""Solicitacoes de ponta a ponta no chat-api (SPEC-023, T024 a T026; historia 1).

Os cenarios 1.1 a 1.6 e os casos de borda do aceite em Arquivadas, do remetente inativo
e das primeiras mensagens simultaneas. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import add_member, create_group
from sqlalchemy import Engine, text

pytestmark = requires_postgres

BASE = "/api/v1/chat"
REQUESTS = f"{BASE}/conversation-requests"


def _seed(chat_app: ChatTestApp) -> None:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")


def _open(chat_app: ChatTestApp, user_id: str, colleague: str) -> str:
    response = chat_app.client.post(
        f"{BASE}/direct-conversations", json={"userId": colleague}, headers=token(user_id)
    )
    assert response.status_code in (200, 201), response.text
    return response.json()["data"]["id"]


def _send(chat_app: ChatTestApp, conversation_id: str, user_id: str, body: str = "Oi!") -> Any:
    response = chat_app.client.post(
        f"{BASE}/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id),
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def _main_list(chat_app: ChatTestApp, user_id: str) -> list[str]:
    response = chat_app.client.get(
        f"{BASE}/conversations", params={"limit": 100}, headers=token(user_id)
    )
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]


def _folder(chat_app: ChatTestApp, user_id: str, folder: str = "inbox") -> list[dict[str, Any]]:
    response = chat_app.client.get(REQUESTS, params={"folder": folder}, headers=token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def _act(chat_app: ChatTestApp, conversation_id: str, user_id: str, action: str) -> Any:
    if action == "delete":
        return chat_app.client.delete(f"{REQUESTS}/{conversation_id}", headers=token(user_id))
    return chat_app.client.post(f"{REQUESTS}/{conversation_id}/{action}", headers=token(user_id))


def _status_of(engine: Engine, conversation_id: str, user_id: str) -> tuple[str, int | None]:
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT request_status, request_first_seq FROM conversation_participants"
                " WHERE conversation_id = :c AND user_id = :u AND left_at IS NULL"
            ),
            {"c": conversation_id, "u": user_id},
        ).one()
    return row.request_status, row.request_first_seq


def _messages(engine: Engine, conversation_id: str) -> int:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT count(*) FROM messages WHERE conversation_id = :c"),
            {"c": conversation_id},
        ).scalar_one()


def test_cenario_1_1_primeira_mensagem_vai_para_solicitacoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    # Antes da mensagem, nem em Solicitacoes.
    assert _folder(chat_app, "u-2") == []

    _send(chat_app, conversation_id, "u-1", "Bom dia, Bruno!")

    assert [item["conversationId"] for item in _folder(chat_app, "u-2")] == [conversation_id]
    assert conversation_id not in _main_list(chat_app, "u-2")
    # Para quem enviou, a conversa continua na lista principal.
    assert conversation_id in _main_list(chat_app, "u-1")
    assert _status_of(clean_engine, conversation_id, "u-2") == ("pending", 1)


def test_cenario_1_2_aceitar_leva_a_lista_e_as_seguintes_entram_direto(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")

    assert _act(chat_app, conversation_id, "u-2", "accept").status_code == 204
    _send(chat_app, conversation_id, "u-1", "Segunda mensagem")

    assert conversation_id in _main_list(chat_app, "u-2")
    assert _folder(chat_app, "u-2") == []
    assert _status_of(clean_engine, conversation_id, "u-2")[0] == "accepted"


def test_cenario_1_3_excluir_so_tira_da_caixa_de_quem_recebe(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")

    assert _act(chat_app, conversation_id, "u-2", "delete").status_code == 204

    assert _folder(chat_app, "u-2") == []
    assert _folder(chat_app, "u-2", "archived") == []
    assert conversation_id not in _main_list(chat_app, "u-2")
    # Nada muda para quem enviou, e a mensagem continua gravada (DEC-007 q1).
    assert conversation_id in _main_list(chat_app, "u-1")
    detail = chat_app.client.get(f"{BASE}/conversations/{conversation_id}", headers=token("u-1"))
    assert "requestStatus" not in detail.json()["data"]["viewer"]
    assert _messages(clean_engine, conversation_id) == 1


def test_cenario_1_4_mensagem_nova_depois_de_excluir_volta_a_solicitacoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1", "Primeira")
    _act(chat_app, conversation_id, "u-2", "delete")

    _send(chat_app, conversation_id, "u-1", "De novo")

    [item] = _folder(chat_app, "u-2")
    assert item["conversationId"] == conversation_id
    assert item["excerpt"] == "De novo"
    assert _status_of(clean_engine, conversation_id, "u-2") == ("pending", 2)


def test_cenario_1_5_arquivar_manda_as_seguintes_para_arquivadas(
    chat_app: ChatTestApp,
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1", "Primeira")
    assert _act(chat_app, conversation_id, "u-2", "archive").status_code == 204

    _send(chat_app, conversation_id, "u-1", "Segunda")

    assert _folder(chat_app, "u-2") == []
    [item] = _folder(chat_app, "u-2", "archived")
    assert item["conversationId"] == conversation_id
    # O excerpt continua sendo o da primeira mensagem da solicitacao.
    assert item["excerpt"] == "Primeira"
    summary = chat_app.client.get(f"{REQUESTS}/summary", headers=token("u-2"))
    assert summary.json()["data"]["pendingCount"] == 0


def test_aceitar_em_arquivadas_leva_a_lista_principal(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")
    _act(chat_app, conversation_id, "u-2", "archive")

    assert _act(chat_app, conversation_id, "u-2", "accept").status_code == 204

    assert _folder(chat_app, "u-2", "archived") == []
    assert conversation_id in _main_list(chat_app, "u-2")


@pytest.mark.parametrize("action", ["accept", "archive", "delete"])
def test_repetir_a_acao_e_idempotente(chat_app: ChatTestApp, action: str) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")

    assert _act(chat_app, conversation_id, "u-2", action).status_code == 204
    assert _act(chat_app, conversation_id, "u-2", action).status_code == 204


def test_remetente_inativo_continua_visivel_e_as_acoes_valem(chat_app: ChatTestApp) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")
    chat_app.users.put("u-1", "inactive", name="Ana Souza")

    [item] = _folder(chat_app, "u-2")
    assert item["sender"]["status"] == "inactive"
    detail = chat_app.client.get(f"{BASE}/conversations/{conversation_id}", headers=token("u-2"))
    assert detail.json()["data"]["readOnly"] is True
    assert _act(chat_app, conversation_id, "u-2", "archive").status_code == 204
    assert _act(chat_app, conversation_id, "u-2", "accept").status_code == 204


def test_responder_aceita_a_conversa(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    _send(chat_app, conversation_id, "u-1")

    _send(chat_app, conversation_id, "u-2", "Oi, Ana!")

    assert _status_of(clean_engine, conversation_id, "u-2")[0] == "accepted"
    assert conversation_id in _main_list(chat_app, "u-2")


# Cenario 1.6: grupos e canais nao passam por Solicitacoes (T025).


def test_cenario_1_6_grupo_e_canal_vao_direto_para_a_lista(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    group_id = create_group(clean_engine, "u-1", "u-2")

    assert group_id in _main_list(chat_app, "u-2")
    assert _folder(chat_app, "u-2") == []
    detail = chat_app.client.get(f"{BASE}/conversations/{group_id}", headers=token("u-2"))
    assert "requestStatus" not in detail.json()["data"]["viewer"]


@pytest.mark.parametrize("action", ["accept", "archive", "delete"])
def test_acoes_em_grupo_e_canal_respondem_409(
    chat_app: ChatTestApp, clean_engine: Engine, action: str
) -> None:
    _seed(chat_app)
    group_id = create_group(clean_engine, "u-1", "u-2")
    with clean_engine.connect() as connection:
        general_id = str(
            connection.execute(
                text("SELECT id FROM conversations WHERE channel_kind = 'general'")
            ).scalar_one()
        )
    add_member(clean_engine, general_id, "u-2")

    for conversation_id in (group_id, general_id):
        response = _act(chat_app, conversation_id, "u-2", action)
        assert response.status_code == 409, conversation_id
        assert response.json()["error"]["code"] == "CONVERSATION_ACTION_NOT_ALLOWED"


# Primeiras mensagens ao mesmo tempo (T026; pesquisa R6).


def test_primeiras_mensagens_simultaneas_ficam_aceitas_para_os_dois(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    _seed(chat_app)
    conversation_id = _open(chat_app, "u-1", "u-2")
    # O colega tambem abre: recebe a mesma conversa.
    assert _open(chat_app, "u-2", "u-1") == conversation_id

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda user: _send(chat_app, conversation_id, user), ["u-1", "u-2"]))

    assert _status_of(clean_engine, conversation_id, "u-1")[0] == "accepted"
    assert _status_of(clean_engine, conversation_id, "u-2")[0] == "accepted"
    assert conversation_id in _main_list(chat_app, "u-1")
    assert conversation_id in _main_list(chat_app, "u-2")
