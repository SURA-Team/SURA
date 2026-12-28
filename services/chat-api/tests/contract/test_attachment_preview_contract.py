"""Contrato de `MessagePreview.attachmentCount` em `listConversations` (SPEC-029).

A previa da ultima mensagem de anexo diz quantos anexos quem consulta recebe; o
reprovado na verificacao conta so para o autor. Nos outros tipos o campo nao vem.
"""

from __future__ import annotations

from typing import Any

from chat_app import ChatTestApp, token
from chat_attachments import files, group, rows, send
from chat_database import requires_postgres
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine, text

pytestmark = requires_postgres

LIST = "/api/v1/chat/conversations"


def _last_message(chat_app: ChatTestApp, conversation_id: str, user_id: str) -> dict[str, Any]:
    listed = chat_app.client.get(LIST, headers=token(user_id))
    assert listed.status_code == 200
    [item] = [i for i in listed.json()["data"]["items"] if i["id"] == conversation_id]
    assert_openapi_schema(item, "ConversationSummary")
    return item["lastMessage"]


def test_album_conta_os_anexos_e_o_reprovado_so_para_o_autor(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    for file_id in ("f-1", "f-2", "f-3"):
        chat_app.files.put(file_id)
    response = send(chat_app, group_id, "dono", "image", files("f-1", "f-2", "f-3"))
    assert response.status_code == 201, response.text
    message_id = response.json()["data"]["id"]
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE message_attachments SET status = 'rejected' "
                "WHERE message_id = :id AND file_id = 'f-2'"
            ),
            {"id": message_id},
        )
    assert rows(
        clean_engine,
        "SELECT count(*) FROM message_attachments WHERE message_id = :id",
        id=message_id,
    ) == [(3,)]

    author = _last_message(chat_app, group_id, "dono")
    member = _last_message(chat_app, group_id, "u-ana")

    assert (author["kind"], author["attachmentCount"]) == ("image", 3)
    assert (member["kind"], member["attachmentCount"]) == ("image", 2)
    assert "body" not in member


def test_documento_conta_um_e_o_texto_nao_traz_o_campo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-doc", content_type="application/pdf", name="escala.pdf")
    assert send(chat_app, group_id, "dono", "document", files("f-doc")).status_code == 201

    assert _last_message(chat_app, group_id, "u-ana")["attachmentCount"] == 1

    assert send(chat_app, group_id, "dono", "text", None, body="Bom dia").status_code == 201
    assert "attachmentCount" not in _last_message(chat_app, group_id, "u-ana")
