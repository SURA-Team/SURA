"""Envio de documento (SPEC-029, T034; cenarios 2.1 e 2.2; pesquisa R2 e R3). Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_attachments import PDF, files, group, message_of, rows, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from sqlalchemy import Engine

from chat_api.domain.attachment import MAX_DOCUMENT_SIZE_BYTES, FileStatus

pytestmark = requires_postgres


def test_cenario_2_1_documento_chega_com_nome_tipo_e_tamanho(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put(
        "f-doc",
        content_type=PDF,
        size_bytes=123_456,
        status=FileStatus.QUARANTINED,
        name="C:\\Users\\dono\\Escala de dezembro.pdf",
    )

    message = sent(send(chat_app, group_id, "dono", "document", files("f-doc")))

    assert message["kind"] == "document"
    assert "body" not in message
    [attachment] = message_of(chat_app, group_id, message["id"], "u-ana")["attachments"]
    assert attachment == {
        "id": message["attachments"][0]["id"],
        "type": "document",
        "status": "verifying",
        "contentType": PDF,
        "sizeBytes": 123_456,
        "name": "Escala de dezembro.pdf",
    }


def test_o_nome_do_documento_nao_entra_na_busca(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-doc", content_type=PDF, name="confidencial.pdf")

    message = sent(send(chat_app, group_id, "dono", "document", files("f-doc")))

    [(search_text,)] = rows(
        clean_engine,
        "SELECT search_text FROM messages WHERE id = :id",
        id=message["id"],
    )
    assert "confidencial" not in (search_text or "")


def test_cenario_2_2_documento_acima_de_25_mb_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put(
        "f-doc", content_type=PDF, size_bytes=MAX_DOCUMENT_SIZE_BYTES + 1
    )

    assert_error(
        send(chat_app, group_id, "dono", "document", files("f-doc")),
        400,
        "VALIDATION_ERROR",
    )
    assert rows(clean_engine, "SELECT count(*) FROM messages") == [(0,)]


def test_tipo_fora_da_lista_e_recusado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-zip", content_type="application/zip")

    assert_error(
        send(chat_app, group_id, "dono", "document", files("f-zip")),
        400,
        "VALIDATION_ERROR",
    )


def test_dois_documentos_na_mesma_mensagem_sao_recusados(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-1", content_type=PDF)
    chat_app.files.put("f-2", content_type=PDF)

    assert_error(
        send(chat_app, group_id, "dono", "document", files("f-1", "f-2")),
        400,
        "VALIDATION_ERROR",
    )
