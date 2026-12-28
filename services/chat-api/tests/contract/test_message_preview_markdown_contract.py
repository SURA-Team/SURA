"""Contrato de `MessagePreview.body` sem marcacao em `listConversations` e
`getConversation` (SPEC-032, T018; cenario 1.7).

`Message.body` continua com a marcacao; so a previa da ultima mensagem sai como texto
simples, cortada em 200 caracteres depois da limpeza (data-model.md, `MessagePreview.body`).
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"

FORMATTED = (
    "**Atenção:** reunião _amanhã_ às ~~9h~~ 10h, sala `B2`\n"
    "- levar o crachá\n"
    "1. ver [o edital](https://exemplo.com.br/edital)"
)
PLAIN = (
    "Atenção: reunião amanhã às 9h 10h, sala B2\n"
    "levar o crachá\n"
    "1. ver o edital"
)


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _send(chat_app: ChatTestApp, conversation_id: str, user_id: str, body: str) -> dict[str, Any]:
    response = chat_app.client.post(
        f"{LIST}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id),
    )
    assert response.status_code == 201
    return response.json()["data"]


def _previews(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> list[dict[str, Any]]:
    listed = chat_app.client.get(LIST, headers=token(user_id))
    assert listed.status_code == 200
    [item] = [i for i in listed.json()["data"]["items"] if i["id"] == conversation_id]
    assert_openapi_schema(item, "ConversationSummary")

    detail = chat_app.client.get(f"{LIST}/{conversation_id}", headers=token(user_id))
    assert detail.status_code == 200
    assert_openapi_schema(detail.json()["data"], "Conversation")

    previews = [item["lastMessage"], detail.json()["data"]["lastMessage"]]
    for preview in previews:
        assert_openapi_schema(preview, "MessagePreview")
    return previews


def test_cenario_1_7_previa_da_ultima_mensagem_sai_sem_marcacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = _send(chat_app, conversation_id, "u-2", FORMATTED)

    # A mensagem guarda o texto como foi escrito, com a marcacao.
    assert sent["body"] == FORMATTED
    for preview in _previews(chat_app, conversation_id, "u-1"):
        assert preview["body"] == PLAIN


def test_cenario_1_7_simbolo_no_ponto_do_corte_nao_aparece(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    _send(chat_app, conversation_id, "u-2", "a" * 199 + "**negrito**")

    for preview in _previews(chat_app, conversation_id, "u-1"):
        assert preview["body"] == "a" * 199 + "n"
