"""Contrato de `editMessage` (SPEC-031, T024; cenarios 1.1, 1.3, 1.4 e 1.6; D-031-1).

Conferido contra os esquemas do Contrato OpenAPI de Chat. Roda com o PostgreSQL de teste
e depois da T037 e da T038 (`requires_edit_core`).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import backdate, edit, requires_edit_core, send
from chat_realtime import create_group
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

pytestmark = [requires_postgres, requires_edit_core]

BASE = "/api/v1/chat/conversations"
PUBLISH_GENERAL = "chat.generalChannel.publish"
WINDOW = 900


def _seed(chat_app: ChatTestApp, engine: Engine) -> str:
    chat_app.users.put("u-1", name="Ana Souza")
    chat_app.users.put("u-2", name="Bruno Costa")
    return create_group(engine, "u-1", "u-2")


def _assert_error(response: Any, status: int, code: str) -> dict[str, Any]:
    assert response.status_code == status, response.text
    payload = response.json()
    assert payload["success"] is False
    assert payload["error"]["code"] == code
    return payload["error"]


def _stored(engine: Engine, message_id: str) -> Any:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT body, seq FROM messages WHERE id = :id"), {"id": message_id}
        ).one()


def _instant(value: str) -> datetime:
    return datetime.fromisoformat(value)


def test_cenario_1_1_autor_edita_e_recebe_a_mensagem_como_ficou(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia! Quarto 206.")

    assert response.status_code == 200, response.text
    payload = response.json()
    assert_openapi_schema(payload, "MessageEnvelope")
    data = payload["data"]
    assert (data["id"], data["seq"], data["kind"]) == (sent["id"], sent["seq"], "text")
    assert data["body"] == "Bom dia! Quarto 206."
    assert data["createdAt"] == sent["createdAt"]
    assert data["clientMessageId"] == sent["clientMessageId"]
    assert _instant(data["editedAt"]) >= _instant(sent["createdAt"])
    # O prazo continua contado do envio (R3).
    assert data["editableUntil"] == sent["editableUntil"]
    assert _instant(data["editableUntil"]) - _instant(data["createdAt"]) == timedelta(
        seconds=WINDOW
    )
    assert "deletion" not in data
    assert _stored(clean_engine, sent["id"]).body == "Bom dia! Quarto 206."


def test_cenario_1_3_depois_do_prazo_responde_409_sem_gravar(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    backdate(clean_engine, sent["id"], WINDOW + 1)

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia!")

    error = _assert_error(response, 409, "MESSAGE_WINDOW_EXPIRED")
    assert_openapi_schema(response.json(), "Error")
    assert "Bom dia" not in str(error)
    assert _stored(clean_engine, sent["id"]).body == "Bom dia"


def test_cenario_1_4_mensagem_de_outra_pessoa_responde_409(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    response = edit(chat_app, conversation_id, sent["id"], "u-2", "Boa tarde")

    _assert_error(response, 409, "CONVERSATION_ACTION_NOT_ALLOWED")
    assert _stored(clean_engine, sent["id"]).body == "Bom dia"


@pytest.mark.parametrize(
    "body",
    ["", "   \n\t ", "a" * 4001, "oi\x00"],
    ids=["vazio", "so-espacos", "4001-caracteres", "controle"],
)
def test_cenario_1_6_texto_invalido_responde_400_no_campo_body(
    chat_app: ChatTestApp, clean_engine: Engine, body: str
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    response = edit(chat_app, conversation_id, sent["id"], "u-1", body)

    error = _assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"] == {"field": "body"}
    assert _stored(clean_engine, sent["id"]).body == "Bom dia"


@pytest.mark.parametrize(
    "payload",
    [{}, {"body": "oi", "extra": 1}, {"body": None}],
    ids=["sem-body", "campo-desconhecido", "body-nulo"],
)
def test_corpo_fora_do_esquema_responde_400(
    chat_app: ChatTestApp, clean_engine: Engine, payload: dict[str, Any]
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"))

    response = chat_app.client.patch(
        f"{BASE}/{conversation_id}/messages/{sent['id']}", json=payload, headers=token("u-1")
    )

    _assert_error(response, 400, "VALIDATION_ERROR")


def test_mensagem_inexistente_responde_404_message_not_found(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    other_id = create_group(clean_engine, "u-1", "u-2", name="Outro")
    sent = send(chat_app, other_id, token("u-1"))

    for message_id in (str(uuid.uuid4()), "nao-e-uuid", sent["id"]):
        response = edit(chat_app, conversation_id, message_id, "u-1")
        _assert_error(response, 404, "MESSAGE_NOT_FOUND")
        assert_openapi_schema(response.json(), "Error")


def test_conversa_inexistente_ou_sem_participacao_responde_404_conversation_not_found(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    chat_app.users.put("u-9")
    sent = send(chat_app, conversation_id, token("u-1"))

    _assert_error(
        edit(chat_app, conversation_id, sent["id"], "u-9"), 404, "CONVERSATION_NOT_FOUND"
    )
    _assert_error(
        edit(chat_app, str(uuid.uuid4()), sent["id"], "u-1"), 404, "CONVERSATION_NOT_FOUND"
    )


def test_canal_geral_sem_a_permissao_de_publicar_responde_403(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    items = chat_app.client.get(BASE, headers=token("u-1")).json()["data"]["items"]
    general_id = next(i["id"] for i in items if i.get("channelKind") == "general")
    sent = send(chat_app, general_id, token("u-1", PUBLISH_GENERAL), "Aviso")

    response = edit(chat_app, general_id, sent["id"], token("u-1"), "Aviso corrigido")

    error = _assert_error(response, 403, "FORBIDDEN")
    assert error["details"]["requiredPermission"] == PUBLISH_GENERAL
    assert _stored(clean_engine, sent["id"]).body == "Aviso"
    ok = edit(chat_app, general_id, sent["id"], token("u-1", PUBLISH_GENERAL), "Aviso!")
    assert ok.status_code == 200, ok.text


def test_mesmo_texto_responde_200_sem_mudanca(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    conversation_id = _seed(chat_app, clean_engine)
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia")

    assert response.status_code == 200, response.text
    assert_openapi_schema(response.json(), "MessageEnvelope")
    data = response.json()["data"]
    assert data["body"] == "Bom dia"
    # Sem edicao gravada: nem "(editada)" (R2, N8).
    assert "editedAt" not in data
