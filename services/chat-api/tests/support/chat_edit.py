"""Apoio dos testes da edicao de mensagens (SPEC-031, historia 1).

`requires_edit_core` pula o teste enquanto o caso de uso `edit_message` (T037) nao existe:
ele e a rota `PATCH` (T038) esperam o merge do #206 (ADR-059). Quando o modulo entrar, os
testes passam a rodar sem mudanca aqui.
"""

from __future__ import annotations

import uuid
from importlib.util import find_spec
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from sqlalchemy import Engine, text

EDIT_CORE_MODULE = "chat_api.application.message_change_service"

requires_edit_core = pytest.mark.skipif(
    find_spec(EDIT_CORE_MODULE) is None,
    reason=(
        "Espera a T037 (caso de uso edit_message, em message_change_service.py) e a rota "
        "PATCH da T038, que esperam o merge do #206 (ADR-059)."
    ),
)

MESSAGES = "/api/v1/chat/conversations/{}/messages"
MESSAGE = "/api/v1/chat/conversations/{}/messages/{}"


def send(
    chat_app: ChatTestApp, conversation_id: str, headers: dict[str, str], body: str = "oi"
) -> dict[str, Any]:
    response = chat_app.client.post(
        MESSAGES.format(conversation_id),
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


def edit(
    chat_app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    headers: dict[str, str] | str,
    body: Any = "texto novo",
) -> Any:
    if isinstance(headers, str):
        headers = token(headers)
    return chat_app.client.patch(
        MESSAGE.format(conversation_id, message_id), json={"body": body}, headers=headers
    )


def delete(
    chat_app: ChatTestApp,
    conversation_id: str,
    message_id: str,
    headers: dict[str, str] | str,
) -> Any:
    """`deleteMessage` (SPEC-031, T058): uma mensagem por pedido, sem corpo."""

    if isinstance(headers, str):
        headers = token(headers)
    return chat_app.client.delete(MESSAGE.format(conversation_id, message_id), headers=headers)


def backdate(engine: Engine, message_id: str, seconds: float) -> None:
    """Poe `created_at` no passado, contado do relogio do banco (`clock_timestamp()`).

    A entrada dos participantes vigentes recua junto, para a mensagem continuar no periodo
    deles (senao a resposta seria o 404 da mensagem anterior a entrada, DEC-017 q3).
    """

    with engine.begin() as connection:
        created_at = connection.execute(
            text(
                "UPDATE messages SET created_at = clock_timestamp() - make_interval(secs => :s)"
                " WHERE id = :id RETURNING conversation_id, created_at"
            ),
            {"s": seconds, "id": message_id},
        ).one()
        connection.execute(
            text(
                "UPDATE conversation_participants SET joined_at = :at"
                " WHERE conversation_id = :cid AND left_at IS NULL AND joined_at > :at"
            ),
            {"at": created_at.created_at, "cid": created_at.conversation_id},
        )
