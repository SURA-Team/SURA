"""`listThreadMessages` e os campos `replyToMessageId` e `threadRootId` do envio contra o
Contrato OpenAPI de Chat (SPEC-030, T044). Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import assert_error, send
from chat_realtime import create_group
from chat_threads import delete_message, send_reply, sent, thread_of
from contract_schemas import assert_openapi_schema
from sqlalchemy import Engine

pytestmark = requires_postgres


def _group(chat_app: ChatTestApp, engine: Engine) -> tuple[str, str]:
    for user_id in ("dono", "u-2", "u-fora"):
        chat_app.users.put(user_id)
    group_id = create_group(engine, "dono", "u-2")
    return group_id, send(chat_app, group_id, "u-2", body="Quem cobre o turno?")["id"]


def test_envio_com_citacao_devolve_reply_to_no_formato_do_contrato(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = send_reply(chat_app, group_id, "dono", "Eu cubro", reply_to=root_id)

    assert response.status_code == 201, response.text
    body = response.json()
    assert_openapi_schema(body, "MessageEnvelope")
    reply_to = body["data"]["replyTo"]
    assert reply_to["messageId"] == root_id
    assert reply_to["author"]["id"] == "u-2"
    assert reply_to["excerpt"] == "Quem cobre o turno?"
    assert "threadRootId" not in body["data"]


def test_envio_em_thread_devolve_thread_root_id(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = send_reply(chat_app, group_id, "dono", "Eu cubro", thread_root=root_id)

    assert response.status_code == 201, response.text
    body = response.json()
    assert_openapi_schema(body, "MessageEnvelope")
    assert body["data"]["threadRootId"] == root_id
    assert "replyTo" not in body["data"]


def test_thread_no_formato_do_contrato_com_paginas(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, root_id = _group(chat_app, clean_engine)
    first = sent(send_reply(chat_app, group_id, "dono", "um", thread_root=root_id))
    second = sent(send_reply(chat_app, group_id, "u-2", "dois", thread_root=root_id))

    # Com `limit=1` ha proxima pagina; o `null` da ultima e conferido a parte (o
    # validador nao le o `nullable` do OpenAPI 3.0).
    response = thread_of(chat_app, group_id, root_id, "dono", limit=1)

    assert response.status_code == 200, response.text
    body = response.json()
    assert_openapi_schema(body, "ThreadPage")
    data = body["data"]
    assert data["root"]["id"] == root_id
    assert data["root"]["thread"]["replyCount"] == 2
    assert [item["id"] for item in data["items"]] == [first["id"]]
    last = thread_of(
        chat_app, group_id, root_id, "dono", limit=1, cursor=data["nextCursor"]
    ).json()["data"]
    assert [item["id"] for item in last["items"]] == [second["id"]]
    assert last["nextCursor"] is None


def test_citacao_e_thread_juntas_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = send_reply(
        chat_app, group_id, "dono", "Eu cubro", reply_to=root_id, thread_root=root_id
    )

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"]["field"] == "threadRootId"


def test_null_nos_campos_novos_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, _ = _group(chat_app, clean_engine)

    for field in ("replyToMessageId", "threadRootId"):
        response = send_reply(chat_app, group_id, "dono", "oi", extra={field: None})
        error = assert_error(response, 400, "VALIDATION_ERROR")
        assert error["details"]["field"] == field


def test_alvo_inexistente_ou_excluido_404(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, root_id = _group(chat_app, clean_engine)
    delete_message(chat_app, group_id, root_id, "u-2")

    for target in (str(uuid.uuid4()), root_id):
        assert_error(
            send_reply(chat_app, group_id, "dono", "oi", reply_to=target),
            404,
            "MESSAGE_NOT_FOUND",
        )
        assert_error(
            send_reply(chat_app, group_id, "dono", "oi", thread_root=target),
            404,
            "MESSAGE_NOT_FOUND",
        )


def test_thread_de_resposta_em_thread_404(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, root_id = _group(chat_app, clean_engine)
    reply = sent(send_reply(chat_app, group_id, "dono", "um", thread_root=root_id))

    assert_error(
        send_reply(chat_app, group_id, "u-2", "dois", thread_root=reply["id"]),
        404,
        "MESSAGE_NOT_FOUND",
    )
    assert_error(thread_of(chat_app, group_id, reply["id"], "dono"), 404, "MESSAGE_NOT_FOUND")


def test_thread_de_quem_nao_participa_404(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = thread_of(chat_app, group_id, root_id, "u-fora")

    assert response.status_code == 404, response.text


def test_thread_com_cursor_invalido_400(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = thread_of(chat_app, group_id, root_id, "dono", cursor="nao-e-cursor")

    error = assert_error(response, 400, "VALIDATION_ERROR")
    assert error["details"]["field"] == "cursor"


def test_thread_com_parametro_desconhecido_400(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id, root_id = _group(chat_app, clean_engine)

    response = thread_of(chat_app, group_id, root_id, "dono", desconhecido="1")

    assert_error(response, 400, "VALIDATION_ERROR")
