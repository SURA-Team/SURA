"""O expurgo da mensagem apaga as reacoes (SPEC-030, T019; pesquisa R9; plano, N13).

A chave `message_reactions.message_id` tem `ON DELETE CASCADE`: o `DELETE` do expurgo
(ADR-059) leva as reacoes, sem extensao nova. Roda com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from chat_app import ChatTestApp
from chat_database import requires_postgres
from chat_pins import send
from chat_reactions import HEART, THUMBS, react, reaction_rows
from chat_realtime import create_group
from sqlalchemy import Engine, text

pytestmark = requires_postgres


def test_mensagem_apagada_do_banco_leva_as_reacoes(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    for user_id in ("dono", "u-2"):
        chat_app.users.put(user_id)
    group_id = create_group(clean_engine, "dono", "u-2")
    first = send(chat_app, group_id, "dono")["id"]
    second = send(chat_app, group_id, "dono")["id"]
    react(chat_app, group_id, first, "u-2", THUMBS)
    react(chat_app, group_id, first, "dono", HEART)
    react(chat_app, group_id, second, "u-2", THUMBS)

    # Como o expurgo do ADR-059: a mensagem sai do banco, e as reacoes saem pelo CASCADE.
    with clean_engine.begin() as connection:
        connection.execute(text("DELETE FROM messages WHERE id = :id"), {"id": first})

    assert reaction_rows(clean_engine) == 1
