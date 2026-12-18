"""Vencimento da fixada pelo relogio do banco (SPEC-034, T020; cenario 1.8; R3).

A fixada com `oneDay` ou `sevenDays` some de `getConversation` quando `expires_at` passa,
sem rotina e sem evento; `always` nao vence. O prazo e ajustado por SQL. Rodam com
`CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import expire_pin, pin, pinned_ids, pinned_rows, send, unpin
from chat_realtime import create_group
from sqlalchemy import Engine, text

pytestmark = requires_postgres


@pytest.mark.parametrize("duration", ["oneDay", "sevenDays"])
def test_fixada_com_prazo_some_quando_vence(
    chat_app: ChatTestApp, clean_engine: Engine, duration: str
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(chat_app, group_id, "u-2")["id"]
    assert pin(chat_app, group_id, message_id, "dono", duration=duration).status_code == 200
    assert pinned_ids(chat_app, group_id, "u-2") == [message_id]

    expire_pin(clean_engine, message_id)

    assert pinned_ids(chat_app, group_id, "u-2") == []
    assert pinned_ids(chat_app, group_id, "dono") == []
    # Sem rotina: a linha so sai na proxima fixacao da conversa.
    assert pinned_rows(clean_engine) == 1
    # Desafixar a vencida nao e mudanca: 204, e nada a avisar.
    assert unpin(chat_app, group_id, message_id, "dono").status_code == 204


def test_fixada_sempre_nao_vence(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(chat_app, group_id, "u-2")["id"]
    assert pin(chat_app, group_id, message_id, "dono", duration="always").status_code == 200

    with clean_engine.begin() as connection:
        connection.execute(
            text("UPDATE pinned_messages SET pinned_at = now() - interval '400 days'")
        )
        expires_at = connection.execute(
            text("SELECT expires_at FROM pinned_messages")
        ).scalar_one()

    assert expires_at is None
    assert pinned_ids(chat_app, group_id, "u-2") == [message_id]


def test_prazo_e_conferido_pelo_relogio_do_banco(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    message_id = send(chat_app, group_id, "u-2")["id"]
    assert pin(chat_app, group_id, message_id, "dono", duration="oneDay").status_code == 200

    with clean_engine.connect() as connection:
        remaining = connection.execute(
            text("SELECT expires_at - clock_timestamp() FROM pinned_messages")
        ).scalar_one()

    assert 23 * 3600 < remaining.total_seconds() <= 24 * 3600
