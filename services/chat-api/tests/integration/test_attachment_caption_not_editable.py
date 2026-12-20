"""Mensagem com anexo nao e editavel (SPEC-029, T053; A6; contrato, `editMessage`): a
legenda da imagem fica como foi enviada. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_attachments import group, rows, send
from chat_database import requires_postgres
from chat_edit import edit
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

pytestmark = requires_postgres


@pytest.mark.parametrize(
    ("kind", "content_type", "attachment", "body"),
    [
        ("image", "image/jpeg", {"fileId": "f-1"}, "legenda"),
        ("document", "application/pdf", {"fileId": "f-1"}, None),
        ("audio", "audio/mp4", {"fileId": "f-1", "durationSeconds": 4}, None),
    ],
)
def test_editar_mensagem_com_anexo_da_409_kind_not_editable(
    chat_app: ChatTestApp,
    clean_engine: Engine,
    kind: str,
    content_type: str,
    attachment: dict[str, object],
    body: str | None,
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1", content_type=content_type)
    message = sent(send(chat_app, group_id, "dono", kind, [attachment], body=body))

    assert_error(
        edit(chat_app, group_id, message["id"], "dono", "outra legenda"),
        409,
        "KIND_NOT_EDITABLE",
    )

    assert rows(
        clean_engine, "SELECT body FROM messages WHERE id = :id", id=message["id"]
    ) == [(body,)]


def test_mensagem_com_anexo_pode_ser_excluida(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1")
    message = sent(send(chat_app, group_id, "dono", "image", [{"fileId": "f-1"}]))

    response = chat_app.client.delete(
        f"/api/v1/chat/conversations/{group_id}/messages/{message['id']}",
        headers={"Authorization": "Bearer dono"},
    )

    assert response.status_code in (200, 204), response.text
