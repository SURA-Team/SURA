"""Rolagem do historico ponta a ponta (SPEC-026, T014; cenarios 1.1 a 1.4; pesquisa R2 e R6).

Conversa de 500 mensagens: abrir pelas mais recentes e subir com `beforeSeq` ate o comeco,
sem faltar nem repetir mensagem; abrir na primeira nao lida com `aroundSeq` e descer com
`afterSeq` ate o fim. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_history import list_messages, seed_messages
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine

from chat_api.domain.participation import LeftReason, open_period

pytestmark = requires_postgres

TOTAL = 500
PAGE = 50
CONVERSATIONS = "/api/v1/chat/conversations"


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    conversation_id = create_group(engine, "u-1", "u-2")
    assert seed_messages(engine, conversation_id, "u-1", TOTAL) == TOTAL
    return conversation_id


def _page(chat_app: ChatTestApp, conversation_id: str, **params: Any) -> dict[str, Any]:
    response = list_messages(chat_app, conversation_id, "u-2", **params)
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    seqs = [m["seq"] for m in data["items"]]
    assert seqs == sorted(seqs), "cada pagina vem em ordem crescente"
    return data


def _seqs(data: dict[str, Any]) -> list[int]:
    return [m["seq"] for m in data["items"]]


def test_cenarios_1_1_1_3_e_1_4_sobe_ate_a_primeira_sem_faltar_nem_repetir(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    # Cenario 1.1: sem parametro, as 50 mais recentes, com a ultima no fim.
    first = _page(chat_app, conversation_id)
    assert _seqs(first) == list(range(TOTAL - PAGE + 1, TOTAL + 1))
    assert (first["hasMoreBefore"], first["hasMoreAfter"]) == (True, False)

    # Cenario 1.3: cada trecho entra acima do que ja esta carregado.
    loaded = _seqs(first)
    data = first
    calls = 1
    while data["hasMoreBefore"]:
        data = _page(chat_app, conversation_id, beforeSeq=loaded[0])
        calls += 1
        assert data["items"], "hasMoreBefore verdadeiro promete mais mensagens"
        assert data["hasMoreAfter"] is True
        loaded = _seqs(data) + loaded
        assert calls <= TOTAL // PAGE + 1, "a rolagem precisa terminar"

    # Cenario 1.4: chegou ao comeco, com as 500 em ordem e sem repeticao.
    assert loaded == list(range(1, TOTAL + 1))
    assert calls == TOTAL // PAGE
    end = _page(chat_app, conversation_id, beforeSeq=1)
    assert end["items"] == [] and end["hasMoreBefore"] is False


def test_cenario_1_2_abre_na_primeira_nao_lida_e_desce_ate_o_fim(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    read = chat_app.client.post(
        f"{CONVERSATIONS}/{conversation_id}/read", json={"lastReadSeq": 120}, headers=token("u-2")
    )
    assert read.status_code == 204
    detail = chat_app.client.get(f"{CONVERSATIONS}/{conversation_id}", headers=token("u-2"))
    viewer = detail.json()["data"]["viewer"]
    assert detail.json()["data"]["hasUnread"] is True
    assert viewer["lastReadSeq"] == 120

    window = _page(chat_app, conversation_id, aroundSeq=viewer["lastReadSeq"] + 1)

    # 25 lidas antes e 25 a partir da primeira nao lida.
    assert _seqs(window) == list(range(96, 146))
    assert _seqs(window).index(121) == PAGE // 2
    assert (window["hasMoreBefore"], window["hasMoreAfter"], window["hasMore"]) == (
        True,
        True,
        True,
    )

    loaded = _seqs(window)
    data = window
    while data["hasMoreAfter"]:
        data = _page(chat_app, conversation_id, afterSeq=loaded[-1])
        loaded = loaded + _seqs(data)
        assert data["hasMoreBefore"] is True
    assert loaded == list(range(96, TOTAL + 1))
    assert data["hasMore"] is False


def test_quem_saiu_e_voltou_rola_pelos_dois_periodos_sem_o_intervalo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    """Decisoes da Fase 2 do plano: a T025 passa as faixas de todos os periodos."""

    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    seed_messages(clean_engine, conversation_id, "u-1", 30)
    with unit_of_work(clean_engine)() as repos:
        repos.conversations.lock_conversation(conversation_id)
        repos.conversations.close_participation(
            conversation_id, "u-2", now(), LeftReason.REMOVED, removed_by="u-1"
        )
    seed_messages(clean_engine, conversation_id, "u-1", 20)
    with unit_of_work(clean_engine)() as repos:
        repos.conversations.lock_conversation(conversation_id)
        repos.conversations.open_participation(conversation_id, open_period("u-2", now()))
    seed_messages(clean_engine, conversation_id, "u-1", 30)

    loaded: list[int] = []
    data = _page(chat_app, conversation_id, limit=20)
    loaded = _seqs(data)
    while data["hasMoreBefore"]:
        data = _page(chat_app, conversation_id, beforeSeq=loaded[0], limit=20)
        loaded = _seqs(data) + loaded

    assert loaded == list(range(1, 31)) + list(range(51, 81))
    # O intervalo fora dos periodos vale so como posicao.
    gap = _page(chat_app, conversation_id, aroundSeq=40, limit=4)
    assert _seqs(gap) == [29, 30, 51, 52]
