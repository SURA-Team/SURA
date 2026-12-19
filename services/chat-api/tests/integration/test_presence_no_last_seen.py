"""Sem "visto por ultimo" (SPEC-027, T023; cenario 1.4, FR-002, SC-002).

A tabela so guarda a validade da linha, que e apagada quando vence; nenhum esquema dos
contratos de Chat tem a ultima vez online; os logs de presenca nao levam o colaborador.
Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import pytest
from chat_app import FakeUsers
from chat_database import requires_postgres
from chat_presence import (
    connect_as,
    next_presence,
    presence_app,
    subscribe,
    sweep_after_grace,
    wait_rows,
)
from chat_realtime import add_active_member, wait_listening
from sqlalchemy import Engine, text

pytestmark = requires_postgres

CONTRACTS = Path(__file__).resolve().parents[4] / "docs" / "04-contratos"
LAST_SEEN = re.compile(
    r"lastSeen|last_seen|lastOnline|vistoPorUltimo|lastActiveAt", re.IGNORECASE
)
SECRET_USER = "colega-secreto-27"


def test_tabela_sem_data_alem_da_validade(clean_engine: Engine) -> None:
    with clean_engine.connect() as connection:
        columns = dict(
            connection.execute(
                text(
                    "SELECT column_name, data_type FROM information_schema.columns"
                    " WHERE table_name = 'chat_presence_connections'"
                )
            ).all()
        )
    dates = [
        name for name, kind in columns.items() if "timestamp" in kind or "date" in kind
    ]
    assert dates == ["expires_at"]


@pytest.mark.parametrize(
    "contract", ["openapi/chat.openapi.yaml", "websocket/chat.asyncapi.yaml"]
)
def test_contratos_sem_ultima_vez_online(contract: str) -> None:
    assert not LAST_SEEN.search((CONTRACTS / contract).read_text(encoding="utf-8"))


def _capture_logs(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Cada registro de log, de qualquer logger, como no teste de dados sensiveis.

    O `fileConfig` do `alembic/env.py`, rodado pela migracao do banco de teste, desliga
    os loggers que ja existiam; eles voltam a registrar durante o teste.
    """

    lines: list[str] = []
    original = logging.Logger.callHandlers

    def capture(self: logging.Logger, record: logging.LogRecord) -> None:
        lines.append(record.getMessage())
        original(self, record)

    monkeypatch.setattr(logging.Logger, "callHandlers", capture)
    for logger in logging.Logger.manager.loggerDict.values():
        if isinstance(logger, logging.Logger) and logger.disabled:
            monkeypatch.setattr(logger, "disabled", False)
    return lines


def test_linha_vencida_e_apagada_e_logs_sem_o_colaborador(
    clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> None:
    lines = _capture_logs(monkeypatch)
    users = FakeUsers()
    for user_id in ("u-1", SECRET_USER):
        users.put(user_id)
        add_active_member(clean_engine, user_id)
    app = presence_app(clean_engine, users)
    with app.client:
        wait_listening(app)
        with connect_as(app, "u-1") as viewer:
            subscribe(viewer, SECRET_USER)
            assert next_presence(viewer) == {SECRET_USER: "away"}
            with connect_as(app, SECRET_USER):
                assert next_presence(viewer) == {SECRET_USER: "online"}
            wait_rows(clean_engine, SECRET_USER, open_rows=0)
            sweep_after_grace(app)
            assert next_presence(viewer) == {SECRET_USER: "away"}
    with clean_engine.connect() as connection:
        remaining = connection.execute(
            text("SELECT count(*) FROM chat_presence_connections WHERE user_id = :u"),
            {"u": SECRET_USER},
        ).scalar_one()
    assert remaining == 0
    presence_logs = [line for line in lines if "chat_presence_" in line]
    assert presence_logs
    assert all(SECRET_USER not in line for line in presence_logs)
