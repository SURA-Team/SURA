"""Envio de imagem com legenda (SPEC-029, T017; cenarios 1.1 e 1.2; pesquisa R2). Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_attachments import attachment_statuses, files, group, message_of, rows, send
from chat_database import requires_postgres
from chat_pins import assert_error
from chat_threads import sent
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def test_cenario_1_1_imagem_com_legenda_chega_aos_participantes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto", name="foto-da-piscina.jpg")

    response = send(
        chat_app, group_id, "dono", "image", files("f-foto"), body="Piscina pronta"
    )

    assert response.status_code == 201, response.text
    assert_openapi_schema(response.json(), "MessageEnvelope")
    message = sent(response)
    assert message["kind"] == "image"
    assert message["body"] == "Piscina pronta"
    [attachment] = message["attachments"]
    assert attachment["type"] == "image"
    assert attachment["status"] == "available"
    assert attachment["contentType"] == "image/jpeg"
    assert attachment["sizeBytes"] == 1000
    # Sem URL, sem `fileId` e sem o nome do arquivo na imagem.
    assert set(attachment) == {"id", "type", "status", "contentType", "sizeBytes"}

    received = message_of(chat_app, group_id, message["id"], "u-ana")
    assert received["attachments"] == message["attachments"]
    # O vinculo foi feito com o `messageId` gravado e o autor.
    assert chat_app.files.linked == [("f-foto", message["id"], "dono")]
    assert attachment_statuses(clean_engine, message["id"]) == ["available"]


def test_a_legenda_entra_na_busca_e_o_nome_do_arquivo_nao(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto", name="segredo-do-arquivo.jpg")

    message = sent(
        send(chat_app, group_id, "dono", "image", files("f-foto"), body="Fachada nova")
    )

    [(search_text,)] = rows(
        clean_engine,
        "SELECT search_text FROM messages WHERE id = :id",
        id=message["id"],
    )
    assert "fachada" in search_text.lower()
    assert "segredo" not in search_text.lower()


def test_o_aviso_nao_leva_o_nome_do_arquivo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto", name="segredo-do-arquivo.jpg")

    sent(send(chat_app, group_id, "dono", "image", files("f-foto")))

    events = rows(clean_engine, "SELECT event::text FROM notification_outbox")
    assert all("segredo" not in event for (event,) in events)


def test_imagem_sem_legenda_e_aceita(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto")

    message = sent(send(chat_app, group_id, "dono", "image", files("f-foto")))

    assert "body" not in message
    assert len(message["attachments"]) == 1


def test_repetir_o_envio_devolve_a_mesma_mensagem_sem_novo_vinculo(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto")
    client_id = str(uuid.uuid4())

    first = send(
        chat_app,
        group_id,
        "dono",
        "image",
        files("f-foto"),
        client_message_id=client_id,
    )
    again = send(
        chat_app,
        group_id,
        "dono",
        "image",
        files("f-foto"),
        client_message_id=client_id,
    )

    assert first.status_code == 201
    assert again.status_code == 200, again.text
    assert again.json()["data"]["id"] == first.json()["data"]["id"]
    assert len(chat_app.files.linked) == 1
    # Outro arquivo com o mesmo `clientMessageId` e conflito.
    chat_app.files.put("f-outra")
    assert_error(
        send(
            chat_app,
            group_id,
            "dono",
            "image",
            files("f-outra"),
            client_message_id=client_id,
        ),
        409,
        "MESSAGE_CLIENT_ID_CONFLICT",
    )


def test_o_token_de_quem_envia_segue_para_o_servico_de_arquivos(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = group(chat_app, clean_engine)
    chat_app.files.put("f-foto")

    sent(send(chat_app, group_id, "dono", "image", files("f-foto")))

    assert chat_app.files.tokens == ["dono"]
