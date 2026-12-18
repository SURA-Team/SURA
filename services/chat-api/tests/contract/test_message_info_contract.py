"""Contrato de `getMessageInfo` (SPEC-025, T035; pesquisa R8, decisao D5), conferido contra
os esquemas do Contrato OpenAPI de Chat: 200, 404 `CONVERSATION_NOT_FOUND` e
`MESSAGE_NOT_FOUND`, 409 `CONVERSATION_ACTION_NOT_ALLOWED` e 503. A entrada nova de
`EXPECTED` fica em `test_contract_coverage.py`.

Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_receipts import mark_read, message_info, open_conversation, send_rest
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

from chat_api.domain.conversation import ConversationType

pytestmark = requires_postgres


def _group(app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("u-1", "u-2", "u-3", "u-9"):
        app.users.put(user_id)
    return open_conversation(engine, ConversationType.GROUP, "u-1", "u-2", "u-3")


def _error_code(response) -> str:  # type: ignore[no-untyped-def]
    return response.json()["error"]["code"]


def test_200_informacoes_da_mensagem(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")
    mark_read(chat_app, conversation_id, "u-2", message["seq"])

    response = message_info(chat_app, conversation_id, message["id"], "u-1")

    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json(), "MessageInfoEnvelope")
    data = response.json()["data"]
    assert (data["messageId"], data["conversationId"], data["seq"]) == (
        message["id"],
        conversation_id,
        message["seq"],
    )
    assert data["deliveryStatus"] == "sent"
    assert [r["profile"]["id"] for r in data["recipients"]] == ["u-2", "u-3"]


def test_404_conversa_que_a_pessoa_nao_ve(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")

    for conversation, user_id in (
        (conversation_id, "u-9"),
        (str(uuid.uuid4()), "u-1"),
    ):
        response = message_info(chat_app, conversation, message["id"], user_id)
        assert response.status_code == 404
        assert_openapi_schema(response.json(), "Error")
        assert _error_code(response) == "CONVERSATION_NOT_FOUND"


def test_404_mensagem_que_a_pessoa_nao_ve(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group(chat_app, clean_engine)
    other_id = open_conversation(clean_engine, ConversationType.GROUP, "u-1", "u-2")
    elsewhere = send_rest(chat_app, other_id, "u-1")

    for message_id in (str(uuid.uuid4()), "nao-e-uuid", elsewhere["id"]):
        response = message_info(chat_app, conversation_id, message_id, "u-1")
        assert response.status_code == 404
        assert_openapi_schema(response.json(), "Error")
        assert _error_code(response) == "MESSAGE_NOT_FOUND"


def test_409_outro_autor_e_canal(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")
    channel_id = open_conversation(clean_engine, ConversationType.CHANNEL, "u-1", "u-2")
    published = send_rest(chat_app, channel_id, "u-1")

    for conversation, message_id, user_id in (
        (conversation_id, message["id"], "u-2"),
        (channel_id, published["id"], "u-1"),
    ):
        response = message_info(chat_app, conversation, message_id, user_id)
        assert response.status_code == 409
        assert_openapi_schema(response.json(), "Error")
        assert _error_code(response) == "CONVERSATION_ACTION_NOT_ALLOWED"
        assert "recipients" not in response.text


def test_503_sem_o_servico_de_usuarios(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _group(chat_app, clean_engine)
    message = send_rest(chat_app, conversation_id, "u-1")
    chat_app.users.down = True

    response = message_info(chat_app, conversation_id, message["id"], "u-1")

    assert response.status_code == 503
    assert_openapi_schema(response.json(), "Error")
