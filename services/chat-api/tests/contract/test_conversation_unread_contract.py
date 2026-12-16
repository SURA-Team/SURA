"""Contrato de `markConversationRead` e de `lastMessage`, `lastSeq` e `hasUnread` em
`listConversations` e `getConversation` (SPEC-024, T029; cenario 1.2; pesquisa R9)."""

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


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    chat_app.users.put("u-3", name="Carla Dias")
    return create_group(engine, "u-1", "u-2")


def _send(chat_app: ChatTestApp, conversation_id: str, user_id: str, body: str = "oi") -> None:
    response = chat_app.client.post(
        f"{LIST}/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": body},
        headers=token(user_id),
    )
    assert response.status_code == 201


def _read(chat_app: ChatTestApp, conversation_id: str, user_id: str, seq: int) -> Any:
    return chat_app.client.post(
        f"{LIST}/{conversation_id}/read", json={"lastReadSeq": seq}, headers=token(user_id)
    )


def _summary(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(LIST, headers=token(user_id))
    assert response.status_code == 200
    [item] = [i for i in response.json()["data"]["items"] if i["id"] == conversation_id]
    assert_openapi_schema(item, "ConversationSummary")
    return item


def _detail(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    response = chat_app.client.get(f"{LIST}/{conversation_id}", headers=token(user_id))
    assert response.status_code == 200
    assert_openapi_schema(response.json()["data"], "Conversation")
    return response.json()["data"]


def test_conversa_sem_mensagens_tem_last_seq_zero(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    item = _summary(chat_app, conversation_id, "u-1")

    assert "lastMessage" not in item
    assert (item["lastSeq"], item["hasUnread"]) == (0, False)


def test_cenario_1_2_mensagem_de_outro_marca_nao_lida_ate_a_leitura(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    _send(chat_app, conversation_id, "u-2", "Bom dia, equipe")

    for view in (
        _summary(chat_app, conversation_id, "u-1"),
        _detail(chat_app, conversation_id, "u-1"),
    ):
        assert view["lastSeq"] == 1
        assert view["hasUnread"] is True
        preview = view["lastMessage"]
        assert_openapi_schema(preview, "MessagePreview")
        assert preview["authorId"] == "u-2"
        assert preview["authorName"] == "Bruno Costa"
        assert preview["body"] == "Bom dia, equipe"
        assert preview["seq"] == 1
        # SPEC-031: `kind` sempre; sem `deletion` na mensagem nao excluida.
        assert preview["kind"] == "text"
        assert "deletion" not in preview
    # A propria mensagem ja conta como lida para o autor.
    assert _summary(chat_app, conversation_id, "u-2")["hasUnread"] is False

    response = _read(chat_app, conversation_id, "u-1", 1)

    assert response.status_code == 204
    assert response.content == b""
    assert _summary(chat_app, conversation_id, "u-1")["hasUnread"] is False
    assert _detail(chat_app, conversation_id, "u-1")["hasUnread"] is False


def test_marca_so_avanca_e_para_no_ultimo_seq(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    for _ in range(3):
        _send(chat_app, conversation_id, "u-2")

    assert _read(chat_app, conversation_id, "u-1", 3).status_code == 204
    assert _read(chat_app, conversation_id, "u-1", 1).status_code == 204
    assert _summary(chat_app, conversation_id, "u-1")["hasUnread"] is False
    # Acima do ultimo `seq`: limitado a ele, e a proxima mensagem volta a marcar.
    assert _read(chat_app, conversation_id, "u-1", 99).status_code == 204
    _send(chat_app, conversation_id, "u-2")
    assert _summary(chat_app, conversation_id, "u-1")["hasUnread"] is True


def test_previa_e_cortada_em_200_caracteres(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    _send(chat_app, conversation_id, "u-2", "😀" * 150 + "a" * 150)

    preview = _summary(chat_app, conversation_id, "u-1")["lastMessage"]

    assert preview["body"] == "😀" * 150 + "a" * 50


def test_marca_invalida_ou_de_quem_nao_participa(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)

    not_member = _read(chat_app, conversation_id, "u-3", 1)
    negative = _read(chat_app, conversation_id, "u-1", -1)
    unknown = chat_app.client.post(
        f"{LIST}/{conversation_id}/read",
        json={"lastReadSeq": 1, "extra": True},
        headers=token("u-1"),
    )

    assert not_member.status_code == 404
    assert not_member.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"
    for response in (negative, unknown):
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "VALIDATION_ERROR"
