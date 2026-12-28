"""Teste de seguranca por periodo da busca (SPEC-033, T024; T7 do mapa; SC-002).

A busca devolve so o que a pessoa podia ler (DEC-017 q2; ADR-042, item 6), com e sem
cada filtro, inclusive com o `conversationId` de uma conversa alheia:

- 2.1: quem nunca participou nao ve nada da conversa, e o `conversationId` dela devolve
  a mesma pagina vazia de uma conversa sem resultado, sem 404 (ADR-019; plano, N3);
- 2.2: quem saiu ve ate a saida e nada depois; dois periodos nao mostram o intervalo;
  quem entrou depois nao ve as mensagens de antes da entrada;
- 2.7: a resposta e a mesma pedida direto na API, com qualquer filtro.

E a consistencia com a leitura (pesquisa R3): para cada pessoa e conversa, o que a busca
devolve e exatamente o que `listConversationMessages` devolve. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_saved import new_category, set_categories
from chat_search import (
    add,
    all_found_ids,
    create_group_api,
    leave,
    readable_ids,
    remove,
    search,
    search_data,
    send,
)
from sqlalchemy import Engine

pytestmark = requires_postgres

WORD = "palavra"
MISSING = "00000000-0000-4000-8000-00000000ffff"
USERS = ("dono", "u-sempre", "u-saiu", "u-volta", "u-novo", "u-fora")


def _send_many(chat_app: ChatTestApp, group_id: str, label: str, count: int) -> list[str]:
    return [
        send(chat_app, group_id, "dono", f"{WORD} {label} {n}")["id"] for n in range(count)
    ]


@pytest.fixture
def scenario(chat_app: ChatTestApp) -> dict[str, Any]:
    """Um grupo com cinco historias de participacao e um segundo grupo so do `u-fora`.

    - `u-sempre`: desde o inicio;
    - `u-saiu`: removido depois do bloco A, saiu de vez;
    - `u-volta`: saiu depois do bloco A (por conta propria) e voltou antes do bloco C;
    - `u-novo`: entrou antes do bloco C;
    - `u-fora`: nunca participou do grupo.
    """

    for user_id in USERS:
        chat_app.users.put(user_id)
    group_id = create_group_api(chat_app, "dono", "u-sempre", "u-saiu", "u-volta")
    other_id = create_group_api(chat_app, "u-fora", "u-2")
    block_a = _send_many(chat_app, group_id, "a", 3)
    remove(chat_app, group_id, "dono", "u-saiu")
    leave(chat_app, group_id, "u-volta")
    block_b = _send_many(chat_app, group_id, "b", 3)
    add(chat_app, group_id, "dono", "u-volta")
    add(chat_app, group_id, "dono", "u-novo")
    block_c = _send_many(chat_app, group_id, "c", 3)
    outside = send(chat_app, other_id, "u-fora", f"{WORD} de outro grupo")["id"]
    return {
        "group": group_id,
        "other": other_id,
        "a": set(block_a),
        "b": set(block_b),
        "c": set(block_c),
        "outside": outside,
    }


def _expected(scenario: dict[str, Any]) -> dict[str, set[str]]:
    a, b, c = scenario["a"], scenario["b"], scenario["c"]
    return {
        "dono": a | b | c,
        "u-sempre": a | b | c,
        "u-saiu": a,
        "u-volta": a | c,
        "u-novo": c,
        "u-fora": set(),
    }


def _group_filter_sets(chat_app: ChatTestApp, scenario: dict[str, Any]) -> list[dict[str, Any]]:
    """As buscas que devem respeitar o periodo, sem filtro e com cada filtro."""

    group_id = scenario["group"]
    return [
        {"q": WORD},
        {"q": WORD, "conversationId": group_id},
        {"q": WORD, "senderId": "dono"},
        {"q": WORD, "createdFrom": "2000-01-01T00:00:00Z"},
        {"q": WORD, "createdTo": "2999-01-01T00:00:00Z"},
        {"conversationId": group_id},
        {"senderId": "dono"},
        {"createdFrom": "2000-01-01T00:00:00Z", "createdTo": "2999-01-01T00:00:00Z"},
        {"conversationId": group_id, "senderId": "dono", "q": WORD},
    ]


def test_cenarios_2_1_2_2_e_2_7_cada_pessoa_so_acha_o_que_lia_com_qualquer_filtro(
    chat_app: ChatTestApp, clean_engine: Engine, scenario: dict[str, Any]
) -> None:
    group_messages = scenario["a"] | scenario["b"] | scenario["c"]
    for user_id, expected in _expected(scenario).items():
        for params in _group_filter_sets(chat_app, scenario):
            found = set(all_found_ids(chat_app, user_id, limit=4, **params))
            assert found & group_messages == expected, (user_id, params)
            if user_id != "u-fora":
                assert scenario["outside"] not in found, (user_id, params)


def test_cenario_2_1_conversa_alheia_em_conversation_id_e_pagina_vazia_sem_404(
    chat_app: ChatTestApp, clean_engine: Engine, scenario: dict[str, Any]
) -> None:
    for conversation_id in (scenario["group"], MISSING, "nao-e-uuid"):
        response = search(chat_app, "u-fora", q=WORD, conversationId=conversation_id)
        assert response.status_code == 200, response.text
        assert response.json() == {"success": True, "data": {"items": [], "nextCursor": None}}
    # O `u-saiu` pede a conversa direto: so o que lia ate sair.
    assert set(
        all_found_ids(chat_app, "u-saiu", conversationId=scenario["group"])
    ) == scenario["a"]


def test_consistencia_a_busca_devolve_exatamente_o_que_a_leitura_devolve(
    chat_app: ChatTestApp, clean_engine: Engine, scenario: dict[str, Any]
) -> None:
    """Pesquisa R3: com uma palavra presente em todas as mensagens, busca e leitura
    devolvem o mesmo conjunto, para cada pessoa e cada conversa."""

    for user_id in USERS:
        for conversation_id in (scenario["group"], scenario["other"]):
            readable = readable_ids(chat_app, conversation_id, user_id) or set()
            found = set(
                all_found_ids(
                    chat_app, user_id, limit=5, q=WORD, conversationId=conversation_id
                )
            )
            assert found == readable, (user_id, conversation_id)


def test_cenario_2_7_categoria_marcada_antes_de_sair_continua_ate_a_saida(
    chat_app: ChatTestApp, clean_engine: Engine, scenario: dict[str, Any]
) -> None:
    group_id = scenario["group"]
    category_id = new_category(chat_app, "u-volta", "Importantes")
    marked = min(scenario["c"])
    response = set_categories(chat_app, group_id, marked, "u-volta", [category_id])
    assert response.status_code == 204, response.text
    leave(chat_app, group_id, "u-volta")
    after_leaving = send(chat_app, group_id, "dono", f"{WORD} depois")["id"]

    found = all_found_ids(chat_app, "u-volta", categoryId=category_id)
    assert found == [marked]
    assert after_leaving not in all_found_ids(chat_app, "u-volta", q=WORD)


def test_quem_entrou_depois_nao_ve_mensagens_antigas_nem_pela_data(
    chat_app: ChatTestApp, clean_engine: Engine, scenario: dict[str, Any]
) -> None:
    data = search_data(
        chat_app,
        "u-novo",
        senderId="dono",
        createdFrom="2000-01-01T00:00:00Z",
        limit=100,
    )
    assert {item["message"]["id"] for item in data["items"]} == scenario["c"]
