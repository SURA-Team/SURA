"""Documento reprovado na verificacao (SPEC-029, T035; cenario 2.3; pesquisa R4): some
para os outros participantes e fica para o autor como `rejected`, sem conteudo a servir.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_attachments import (
    PDF,
    attachment_url,
    files,
    group,
    message_of,
    send,
    verifier,
)
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

from chat_api.domain.attachment import FileStatus, ReadUrlOutcome

pytestmark = requires_postgres


def test_cenario_2_3_documento_reprovado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put(
        "f-doc", content_type=PDF, status=FileStatus.QUARANTINED, name="v.pdf"
    )
    message = sent(send(chat_app, group_id, "dono", "document", files("f-doc")))
    attachment_id = message["attachments"][0]["id"]
    chat_app.files.outcomes["f-doc"] = ReadUrlOutcome.NOT_FOUND

    report = verifier(clean_engine, chat_app.files).run()

    assert report.rejected == 1
    assert "attachments" not in message_of(chat_app, group_id, message["id"], "u-ana")
    [own] = message_of(chat_app, group_id, message["id"], "dono")["attachments"]
    assert (own["status"], own["name"]) == ("rejected", "v.pdf")
    for user_id in ("dono", "u-ana"):
        assert_error(
            attachment_url(chat_app, group_id, message["id"], attachment_id, user_id),
            404,
            "MESSAGE_NOT_FOUND",
        )
