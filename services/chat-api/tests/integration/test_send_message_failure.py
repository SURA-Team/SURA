"""Falha do banco no envio (SPEC-024, T058; cenario 3.5).

Com o banco do Chat indisponivel, `sendMessage` responde 503 sem gravar e sem evento. Se
a falha vem no meio da gravacao, a transacao e desfeita inteira: nem a mensagem nem o
aviso `pg_notify` ficam. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from chat_app import ChatTestApp, token
from chat_database import requires_postgres
from chat_realtime import create_group
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from chat_api.api.dependencies import get_session_factory
from chat_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from chat_api.infrastructure.realtime.postgres_notifier import PostgresRealtimeNotifier

pytestmark = requires_postgres

# Porta sem servidor: a conexao e recusada na hora.
UNREACHABLE_DATABASE = "postgresql+psycopg://sura_chat@127.0.0.1:1/chat_test?connect_timeout=1"


def _send(app: ChatTestApp, conversation_id: str) -> Any:
    return app.client.post(
        f"/api/v1/chat/conversations/{conversation_id}/messages",
        json={"clientMessageId": str(uuid.uuid4()), "body": "oi"},
        headers=token("u-1"),
    )


def _state(engine: Engine) -> tuple[int, int]:
    with engine.connect() as connection:
        messages = connection.execute(text("SELECT count(*) FROM messages")).scalar_one()
        last_seq = connection.execute(text("SELECT max(last_seq) FROM conversations")).scalar_one()
    return messages, last_seq


def test_banco_fora_do_ar_responde_503(chat_app: ChatTestApp, clean_engine: Engine) -> None:
    chat_app.users.put("u-1")
    conversation_id = create_group(clean_engine, "u-1", "u-2")
    unreachable = create_session_factory(create_database_engine(UNREACHABLE_DATABASE))
    chat_app.client.app.dependency_overrides[get_session_factory] = lambda: unreachable  # type: ignore[attr-defined]

    response = _send(chat_app, conversation_id)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "127.0.0.1" not in response.text
    assert _state(clean_engine) == (0, 0)


def test_falha_no_meio_da_gravacao_desfaz_tudo(
    realtime_app: ChatTestApp, clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    from chat_realtime import connect, receive_json_within

    for user_id in ("u-1", "u-2"):
        realtime_app.users.put(user_id)
    conversation_id = create_group(clean_engine, "u-1", "u-2")

    def fail(*_: object, **__: object) -> None:
        raise OperationalError("SELECT pg_notify", {}, ConnectionError("queda"))

    with connect(realtime_app, "u-2") as member:
        monkeypatch.setattr(PostgresRealtimeNotifier, "notify_message", fail)
        response = _send(realtime_app, conversation_id)
        monkeypatch.undo()

        assert response.status_code == 503
        assert _state(clean_engine) == (0, 0)
        # Nenhum evento da tentativa que falhou: o proximo e o da mensagem seguinte.
        assert _send(realtime_app, conversation_id).status_code == 201
        assert receive_json_within(member)["data"]["message"]["seq"] == 1
