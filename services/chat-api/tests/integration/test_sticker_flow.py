"""Figurinha de ponta a ponta no banco (SPEC-030, T058; cenario 4.2; pesquisa R6). Rodam
com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import edit
from chat_pins import assert_error
from chat_realtime import create_group
from chat_threads import list_items, sent
from sqlalchemy import Engine, text

pytestmark = requires_postgres

MESSAGES = "/api/v1/chat/conversations/{}/messages"


def _group(chat_app: ChatTestApp, engine: Engine) -> str:
    for user_id in ("dono", "u-ana"):
        chat_app.users.put(user_id)
    return create_group(engine, "dono", "u-ana")


def _send(
    chat_app: ChatTestApp, conversation_id: str, user_id: str, **fields: Any
) -> Any:
    payload = {"clientMessageId": str(uuid.uuid4()), **fields}
    return chat_app.client.post(
        MESSAGES.format(conversation_id), json=payload, headers=token(user_id)
    )


def test_cenario_4_2_figurinha_chega_como_mensagem_aos_participantes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)

    sticker = sent(_send(chat_app, group_id, "dono", kind="sticker", stickerId="sura-03"))

    assert sticker["kind"] == "sticker"
    assert sticker["sticker"] == {"id": "sura-03"}
    assert sticker["body"] is None
    received = next(
        item for item in list_items(chat_app, group_id, "u-ana") if item["id"] == sticker["id"]
    )
    assert received["kind"] == "sticker"
    assert received["sticker"] == {"id": "sura-03"}
    with clean_engine.connect() as connection:
        row = connection.execute(
            text("SELECT kind, sticker_id, body FROM messages WHERE id = :id"),
            {"id": sticker["id"]},
        ).one()
    assert tuple(row) == ("sticker", "sura-03", None)


def test_id_fora_da_lista_da_400_e_nada_e_gravado(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)

    body = assert_error(
        _send(chat_app, group_id, "dono", kind="sticker", stickerId="sura-99"),
        400,
        "VALIDATION_ERROR",
    )

    assert "sura-99" not in str(body)
    with clean_engine.connect() as connection:
        count = connection.execute(
            text("SELECT count(*) FROM messages WHERE conversation_id = :id"), {"id": group_id}
        ).scalar_one()
    assert count == 0


def test_figurinha_com_texto_ou_texto_com_figurinha_da_400(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)

    assert_error(
        _send(chat_app, group_id, "dono", kind="sticker", stickerId="sura-01", body="oi"),
        400,
        "VALIDATION_ERROR",
    )
    assert_error(
        _send(chat_app, group_id, "dono", body="oi", stickerId="sura-01"),
        400,
        "VALIDATION_ERROR",
    )


def test_repeticao_com_outra_figurinha_e_conflito(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    group_id = _group(chat_app, clean_engine)
    client_id = str(uuid.uuid4())
    first = chat_app.client.post(
        MESSAGES.format(group_id),
        json={"clientMessageId": client_id, "kind": "sticker", "stickerId": "sura-01"},
        headers=token("dono"),
    )
    again = chat_app.client.post(
        MESSAGES.format(group_id),
        json={"clientMessageId": client_id, "kind": "sticker", "stickerId": "sura-01"},
        headers=token("dono"),
    )
    other = chat_app.client.post(
        MESSAGES.format(group_id),
        json={"clientMessageId": client_id, "kind": "sticker", "stickerId": "sura-02"},
        headers=token("dono"),
    )

    assert first.status_code == 201
    assert again.status_code == 200
    assert again.json()["data"]["id"] == first.json()["data"]["id"]
    assert other.status_code == 409


def test_figurinha_nao_e_editavel(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    group_id = _group(chat_app, clean_engine)
    sticker = sent(_send(chat_app, group_id, "dono", kind="sticker", stickerId="sura-05"))

    assert_error(edit(chat_app, group_id, sticker["id"], "dono"), 409, "KIND_NOT_EDITABLE")
