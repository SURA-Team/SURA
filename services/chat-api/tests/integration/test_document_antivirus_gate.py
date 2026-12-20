"""Documento so com a verificacao de virus (SPEC-029, T033; cenario 2.4; pesquisa R3 e
R4; ADR-023): sem o arquivo no Servico de Arquivos, que recusa o upload de documento
quando o antivirus do ambiente esta desligado, o envio responde 400 e nada e gravado; o
arquivo em quarentena entra como `verifying` e o conteudo so sai depois da liberacao.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_attachments import PDF, attachment_url, files, group, rows, send, verifier
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

from chat_api.domain.attachment import FileStatus, ReadUrlOutcome

pytestmark = requires_postgres


def test_documento_inexistente_no_servico_de_arquivos_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)

    error = assert_error(
        send(chat_app, group_id, "dono", "document", files("f-sem-antivirus")),
        400,
        "VALIDATION_ERROR",
    )

    assert error["details"] == {"field": "attachments"}
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]


def test_documento_em_quarentena_so_e_servido_depois_da_liberacao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put(
        "f-doc", content_type=PDF, status=FileStatus.QUARANTINED, name="a.pdf"
    )
    message = sent(send(chat_app, group_id, "dono", "document", files("f-doc")))
    attachment_id = message["attachments"][0]["id"]
    assert message["attachments"][0]["status"] == "verifying"

    assert_error(
        attachment_url(chat_app, group_id, message["id"], attachment_id, "u-ana"),
        409,
        "FILE_IN_QUARANTINE",
    )

    chat_app.files.outcomes["f-doc"] = ReadUrlOutcome.RELEASED
    verifier(clean_engine, chat_app.files).run()

    response = attachment_url(chat_app, group_id, message["id"], attachment_id, "u-ana")
    assert response.status_code == 200, response.text
