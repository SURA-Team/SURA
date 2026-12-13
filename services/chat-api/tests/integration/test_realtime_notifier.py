"""Aviso entre instancias pelo `NOTIFY` do PostgreSQL (SPEC-024, T020 e T021; pesquisa R2).

O aviso so chega a escuta depois do commit, nunca se a transacao for desfeita, e a escuta
volta sozinha depois de uma queda da conexao. Rodam com `CHAT_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import asyncio
from typing import Any

from chat_database import postgres_url, requires_postgres
from chat_realtime import run_async
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from chat_api.infrastructure.realtime.postgres_notifier import (
    PostgresRealtimeListener,
    PostgresRealtimeNotifier,
    libpq_dsn,
)

pytestmark = requires_postgres

WAIT_SECONDS = 5.0


class _Inbox:
    def __init__(self) -> None:
        self.notices: list[dict[str, Any]] = []
        self._arrived = asyncio.Event()

    async def handle(self, payload: dict[str, Any]) -> None:
        self.notices.append(payload)
        self._arrived.set()

    async def wait(self, timeout: float = WAIT_SECONDS) -> None:
        await asyncio.wait_for(self._arrived.wait(), timeout)
        self._arrived.clear()


def _notify_in_transaction(engine: Engine, message_id: str, *, commit: bool) -> None:
    with Session(engine) as session:
        PostgresRealtimeNotifier(session).notify_message("conv-1", message_id, "corr-1")
        if commit:
            session.commit()
        else:
            session.rollback()


def _terminate_listener_backend(engine: Engine) -> None:
    with engine.begin() as connection:
        terminated = connection.exec_driver_sql(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = current_database() AND pid <> pg_backend_pid()"
            " AND query = 'LISTEN chat_realtime'"
        ).scalars()
        assert list(terminated) == [True]


def test_url_do_sqlalchemy_vira_dsn_do_libpq() -> None:
    assert libpq_dsn("postgresql+psycopg://u@h:5432/db") == "postgresql://u@h:5432/db"
    assert libpq_dsn("postgresql://u@h/db") == "postgresql://u@h/db"


def test_aviso_so_chega_depois_do_commit(clean_engine: Engine) -> None:
    async def scenario() -> list[dict[str, Any]]:
        inbox = _Inbox()
        listener = PostgresRealtimeListener(postgres_url(), inbox.handle)
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            await asyncio.to_thread(_notify_in_transaction, clean_engine, "desfeita", commit=False)
            await asyncio.to_thread(_notify_in_transaction, clean_engine, "gravada", commit=True)
            await inbox.wait()
            # Da tempo para um aviso indevido chegar antes de conferir.
            await asyncio.sleep(0.2)
            return inbox.notices
        finally:
            await listener.stop()

    notices = run_async(scenario())

    assert notices == [
        {
            "type": "message",
            "conversationId": "conv-1",
            "messageId": "gravada",
            "correlationId": "corr-1",
        }
    ]


def test_escuta_reconecta_depois_de_uma_queda(clean_engine: Engine) -> None:
    async def scenario() -> list[dict[str, Any]]:
        inbox = _Inbox()
        listener = PostgresRealtimeListener(
            postgres_url(), inbox.handle, min_backoff_seconds=0.05, max_backoff_seconds=0.1
        )
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            # Queda como a de producao: o servidor encerra a conexao da escuta.
            await asyncio.to_thread(_terminate_listener_backend, clean_engine)
            # A escuta cai e volta: espera ela marcar a queda e voltar a escutar.
            for _ in range(100):
                if not listener.is_listening:
                    break
                await asyncio.sleep(0.01)
            await listener.wait_until_listening(WAIT_SECONDS)
            await asyncio.to_thread(_notify_in_transaction, clean_engine, "depois", commit=True)
            await inbox.wait()
            return inbox.notices
        finally:
            await listener.stop()

    notices = run_async(scenario())

    assert [notice["messageId"] for notice in notices] == ["depois"]


def test_aviso_invalido_ou_tratador_com_erro_nao_param_a_escuta(clean_engine: Engine) -> None:
    async def scenario() -> list[str]:
        received: list[str] = []
        arrived = asyncio.Event()

        async def handler(payload: dict[str, Any]) -> None:
            if payload["messageId"] == "falha":
                raise RuntimeError("tratador com erro")
            received.append(payload["messageId"])
            arrived.set()

        listener = PostgresRealtimeListener(postgres_url(), handler)
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            with clean_engine.begin() as connection:
                connection.exec_driver_sql("SELECT pg_notify('chat_realtime', 'nao e json')")
            await asyncio.to_thread(_notify_in_transaction, clean_engine, "falha", commit=True)
            await asyncio.to_thread(_notify_in_transaction, clean_engine, "ok", commit=True)
            await asyncio.wait_for(arrived.wait(), WAIT_SECONDS)
            return received
        finally:
            await listener.stop()

    assert run_async(scenario()) == ["ok"]
