"""Prazo da edicao pelo relogio do banco (SPEC-031, T028; FR-001, SC-001; pesquisa R3).

`created_at` e gravado pelo `clock_timestamp()` do PostgreSQL, e o instante do pedido e
lido do mesmo relogio, na transacao da edicao. O relogio da instancia do `chat-api` nao
entra na conta: atrasado, ele nao estende o prazo.

- Repositorio e regra (rodam ja): o instante de `database_now()` e a regra de T032.
- Ponta a ponta pela rota (depois da T037 e da T038): `requires_edit_core`.

Rodam com `CHAT_TEST_POSTGRES_URL` (veja `tests/support/chat_database.py`).
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_edit import EDIT_CORE_MODULE, backdate, edit, requires_edit_core, send
from chat_realtime import create_group, now, unit_of_work
from sqlalchemy import Engine, text

from chat_api.domain.message import EditRefusal, edit_refusal

pytestmark = requires_postgres

WINDOW = 900
# Relogio da instancia uma hora atrasado em relacao ao banco.
INSTANCE_LAG = timedelta(hours=1)


def _sent(engine: Engine, conversation_id: str, author: str, age_seconds: float) -> str:
    with unit_of_work(engine)() as repos:
        message, _ = repos.messages.append(conversation_id, author, str(uuid.uuid4()), "oi")
    backdate(engine, message.id, age_seconds)
    return message.id


def _refusal_at_database_clock(
    engine: Engine, conversation_id: str, message_id: str
) -> EditRefusal | None:
    with unit_of_work(engine)() as repos:
        # A primeira instrucao da transacao, antes da trava (R3).
        requested_at = repos.messages.database_now()
        message = repos.messages.lock_for_change(
            conversation_id, message_id, since=requested_at - timedelta(days=1)
        )
        assert message is not None
        # O relogio da instancia, atrasado, aceitaria a edicao.
        assert now() - INSTANCE_LAG <= message.created_at + timedelta(seconds=WINDOW)
        return edit_refusal(
            message,
            editor_user_id="user-1",
            now=requested_at,
            edit_window_seconds=WINDOW,
            publish_refusal=None,
        )


def test_pedido_depois_do_limite_pelo_banco_e_recusado(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    late = _sent(clean_engine, conversation_id, "user-1", WINDOW + 1)

    assert _refusal_at_database_clock(clean_engine, conversation_id, late) is (
        EditRefusal.WINDOW_EXPIRED
    )


def test_pedido_antes_do_limite_pelo_banco_e_aceito(clean_engine: Engine) -> None:
    conversation_id = create_group(clean_engine, "user-1", "user-2")
    in_time = _sent(clean_engine, conversation_id, "user-1", WINDOW - 30)

    assert _refusal_at_database_clock(clean_engine, conversation_id, in_time) is None


@requires_edit_core
def test_rota_recusa_depois_do_prazo_mesmo_com_a_instancia_atrasada(
    chat_app: ChatTestApp, clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    backdate(clean_engine, sent["id"], WINDOW + 1)
    # Se o caso de uso tiver um relogio proprio, ele fica atrasado; o prazo continua o do
    # banco.
    monkeypatch.setattr(
        f"{EDIT_CORE_MODULE}.utc_now", lambda: now() - INSTANCE_LAG, raising=False
    )

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia!")

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "MESSAGE_WINDOW_EXPIRED"
    with clean_engine.connect() as connection:
        body = connection.execute(
            text("SELECT body FROM messages WHERE id = :id"), {"id": sent["id"]}
        ).scalar_one()
    assert body == "Bom dia"


@requires_edit_core
def test_rota_aceita_dentro_do_prazo_pelo_banco(
    chat_app: ChatTestApp, clean_engine: Engine
) -> None:
    chat_app.users.put("u-1")
    chat_app.users.put("u-2")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    sent = send(chat_app, conversation_id, token("u-1"), "Bom dia")
    backdate(clean_engine, sent["id"], WINDOW - 30)

    response = edit(chat_app, conversation_id, sent["id"], "u-1", "Bom dia!")

    assert response.status_code == 200, response.text
