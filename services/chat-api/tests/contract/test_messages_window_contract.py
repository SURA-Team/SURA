"""Contrato dos modos de `listConversationMessages` (SPEC-026, T015; cenarios 1.1, 1.3 e
1.4; pesquisa R2), conferido contra o esquema da resposta no Contrato OpenAPI de Chat.

Conversa de 10 mensagens. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_history import assert_messages_response, list_messages, seed_messages
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

TOTAL = 10


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    conversation_id = create_group(engine, "u-1", "u-2")
    seed_messages(engine, conversation_id, "u-2", TOTAL)
    return conversation_id


@pytest.mark.parametrize(
    ("params", "seqs", "more_before", "more_after", "more"),
    [
        ({"limit": 4}, [7, 8, 9, 10], True, False, True),
        ({}, list(range(1, 11)), False, False, False),
        ({"afterSeq": 3, "limit": 4}, [4, 5, 6, 7], True, True, True),
        ({"afterSeq": 8}, [9, 10], True, False, False),
        ({"beforeSeq": 6, "limit": 3}, [3, 4, 5], True, True, True),
        ({"beforeSeq": 4}, [1, 2, 3], False, True, False),
        ({"aroundSeq": 5, "limit": 4}, [3, 4, 5, 6], True, True, True),
        ({"aroundSeq": 5, "limit": 5}, [3, 4, 5, 6, 7], True, True, True),
        ({"aroundSeq": 2, "limit": 6}, [1, 2, 3, 4], False, True, True),
        ({"aroundSeq": 10, "limit": 6}, [7, 8, 9, 10], True, False, True),
    ],
    ids=[
        "mais-recentes",
        "conversa-inteira",
        "after",
        "after-no-fim",
        "before",
        "before-no-comeco",
        "around-limit-par",
        "around-limit-impar",
        "around-lado-curto-antes",
        "around-lado-curto-depois",
    ],
)
def test_cenarios_1_1_e_1_3_quatro_modos(
    chat_app: ChatTestApp,
    clean_engine: Engine,
    params: dict[str, Any],
    seqs: list[int],
    more_before: bool,
    more_after: bool,
    more: bool,
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = list_messages(chat_app, conversation_id, "u-1", **params)

    assert response.status_code == 200
    payload = response.json()
    assert_messages_response(payload)
    data = payload["data"]
    assert set(data) == {"items", "hasMore", "hasMoreBefore", "hasMoreAfter"}
    for item in data["items"]:
        assert_openapi_schema(item, "Message")
    # Sempre em ordem crescente de `seq`, em todos os modos.
    assert [m["seq"] for m in data["items"]] == seqs
    assert (data["hasMoreBefore"], data["hasMoreAfter"], data["hasMore"]) == (
        more_before,
        more_after,
        more,
    )


@pytest.mark.parametrize(
    ("params", "more_before", "more_after"),
    [
        ({"beforeSeq": 1}, False, True),
        ({"afterSeq": TOTAL}, True, False),
        ({"aroundSeq": 99, "limit": 1}, True, False),
    ],
    ids=["before-1", "after-ultimo", "around-alem-do-ultimo"],
)
def test_cenario_1_4_pagina_vazia_diz_o_que_ha_em_volta(
    chat_app: ChatTestApp,
    clean_engine: Engine,
    params: dict[str, Any],
    more_before: bool,
    more_after: bool,
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = list_messages(chat_app, conversation_id, "u-1", **params)

    assert response.status_code == 200
    assert_messages_response(response.json())
    data = response.json()["data"]
    assert data["items"] == []
    assert (data["hasMoreBefore"], data["hasMoreAfter"]) == (more_before, more_after)


def test_seq_alem_do_ultimo_nao_e_erro(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = list_messages(chat_app, conversation_id, "u-1", aroundSeq=500, limit=4)

    assert response.status_code == 200
    data = response.json()["data"]
    assert [m["seq"] for m in data["items"]] == [9, 10]
    assert (data["hasMoreBefore"], data["hasMoreAfter"]) == (True, False)


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"afterSeq": 1, "beforeSeq": 5}, "beforeSeq"),
        ({"afterSeq": 1, "aroundSeq": 5}, "aroundSeq"),
        ({"beforeSeq": 5, "aroundSeq": 5}, "aroundSeq"),
        ({"afterSeq": 1, "beforeSeq": 5, "aroundSeq": 5}, "beforeSeq"),
        ({"beforeSeq": 0}, "beforeSeq"),
        ({"aroundSeq": 0}, "aroundSeq"),
        ({"beforeSeq": -3}, "beforeSeq"),
        ({"aroundSeq": "abc"}, "aroundSeq"),
    ],
    ids=[
        "after-e-before",
        "after-e-around",
        "before-e-around",
        "os-tres",
        "before-0",
        "around-0",
        "before-negativo",
        "around-nao-inteiro",
    ],
)
def test_modo_invalido_responde_400_com_o_campo(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, Any], field: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    response = list_messages(chat_app, conversation_id, "u-1", **params)

    assert response.status_code == 400
    payload = response.json()
    assert_openapi_schema(payload, "Error")
    assert payload["error"]["code"] == "VALIDATION_ERROR"
    assert payload["error"]["details"] == {"field": field}
    # Nunca ecoa o valor recebido (ADR-011).
    assert "abc" not in response.text


@pytest.mark.parametrize(
    "params",
    [{"beforeSeq": 5}, {"aroundSeq": 5}],
    ids=["before", "around"],
)
def test_quem_nao_participa_recebe_404_nos_modos_novos(
    chat_app: ChatTestApp, clean_engine: Engine, params: dict[str, Any]
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    chat_app.users.put("u-3")

    for response in (
        list_messages(chat_app, conversation_id, "u-3", **params),
        list_messages(chat_app, str(uuid.uuid4()), "u-1", **params),
    ):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
