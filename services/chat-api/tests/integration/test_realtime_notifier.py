"""Aviso entre instancias pelo `NOTIFY` do PostgreSQL (SPEC-024, T020 e T021; pesquisa R2).

O aviso so chega a escuta depois do commit, nunca se a transacao for desfeita, e a escuta
volta sozinha depois de uma queda da conexao. Os avisos de uma conversa chegam em ordem,
um de cada vez, e uma conversa lenta nao segura as outras (fila por conversa, pesquisa
R5). Rodam com `CHAT_TEST_POSTGRES_URL`.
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
    notice_queue_key,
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


def _notify_message(engine: Engine, conversation_id: str, message_id: str) -> None:
    with Session(engine) as session:
        PostgresRealtimeNotifier(session).notify_message(conversation_id, message_id, None)
        session.commit()


def _notify_close_user(engine: Engine, user_id: str) -> None:
    with Session(engine) as session:
        PostgresRealtimeNotifier(session).notify_close_user(user_id, "userInactivated", None)
        session.commit()


def _notice_name(payload: dict[str, Any]) -> str:
    return payload.get("messageId") or f"close:{payload.get('userId')}"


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


def test_fila_do_aviso_e_a_conversa_da_mensagem() -> None:
    assert notice_queue_key({"type": "message", "conversationId": "c-1"}) == "c-1"
    # SPEC-025 (decisao D15): o recibo entra na fila da conversa, depois da mensagem.
    assert notice_queue_key({"type": "receipts", "conversationId": "c-1"}) == "c-1"
    assert notice_queue_key({"type": "closeUser", "userId": "u-1"}) is None
    assert notice_queue_key({"type": "message"}) is None
    assert notice_queue_key({"type": "outro", "conversationId": "c-1"}) is None


def test_conversa_lenta_nao_segura_as_outras(clean_engine: Engine) -> None:
    async def scenario() -> tuple[list[str], list[str]]:
        release = asyncio.Event()
        fast_arrived = asyncio.Event()
        while_slow: list[str] = []
        handled: list[str] = []

        async def handler(payload: dict[str, Any]) -> None:
            if payload["conversationId"] == "conv-lenta":
                # Como uma consulta lenta ao Servico de Usuarios ou um socket lento.
                await release.wait()
            else:
                while_slow.append(payload["messageId"])
                fast_arrived.set()
            handled.append(payload["messageId"])

        listener = PostgresRealtimeListener(postgres_url(), handler)
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            await asyncio.to_thread(_notify_message, clean_engine, "conv-lenta", "lenta")
            await asyncio.to_thread(_notify_message, clean_engine, "conv-rapida", "rapida")
            await asyncio.wait_for(fast_arrived.wait(), WAIT_SECONDS)
            release.set()
            for _ in range(500):
                if len(handled) == 2:
                    break
                await asyncio.sleep(0.01)
            return while_slow, handled
        finally:
            release.set()
            await listener.stop()

    while_slow, handled = run_async(scenario())

    assert while_slow == ["rapida"]
    assert handled == ["rapida", "lenta"]


def test_avisos_da_mesma_conversa_seguem_em_ordem_um_de_cada_vez(clean_engine: Engine) -> None:
    async def scenario() -> tuple[list[str], int]:
        events: list[str] = []
        in_progress = 0
        most_at_once = 0
        done = asyncio.Event()

        async def handler(payload: dict[str, Any]) -> None:
            nonlocal in_progress, most_at_once
            in_progress += 1
            most_at_once = max(most_at_once, in_progress)
            # O primeiro demora: os seguintes chegam e esperam na fila da conversa.
            await asyncio.sleep(0.3 if payload["messageId"] == "m-1" else 0.01)
            events.append(payload["messageId"])
            in_progress -= 1
            if len(events) == 3:
                done.set()

        listener = PostgresRealtimeListener(postgres_url(), handler)
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            for message_id in ("m-1", "m-2", "m-3"):
                await asyncio.to_thread(_notify_message, clean_engine, "conv-1", message_id)
            await asyncio.wait_for(done.wait(), WAIT_SECONDS)
            return events, most_at_once
        finally:
            await listener.stop()

    events, most_at_once = run_async(scenario())

    assert events == ["m-1", "m-2", "m-3"]
    assert most_at_once == 1


def test_fechamento_do_usuario_termina_antes_das_mensagens_seguintes(
    clean_engine: Engine,
) -> None:
    async def scenario() -> list[str]:
        events: list[str] = []
        done = asyncio.Event()

        async def handler(payload: dict[str, Any]) -> None:
            name = _notice_name(payload)
            events.append(f"inicio:{name}")
            if payload["type"] == "closeUser":
                await asyncio.sleep(0.3)
            events.append(f"fim:{name}")
            if name == "depois":
                done.set()

        listener = PostgresRealtimeListener(postgres_url(), handler)
        await listener.start()
        try:
            await listener.wait_until_listening(WAIT_SECONDS)
            await asyncio.to_thread(_notify_close_user, clean_engine, "u-1")
            await asyncio.to_thread(_notify_message, clean_engine, "conv-1", "depois")
            await asyncio.wait_for(done.wait(), WAIT_SECONDS)
            return events
        finally:
            await listener.stop()

    assert run_async(scenario()) == [
        "inicio:close:u-1",
        "fim:close:u-1",
        "inicio:depois",
        "fim:depois",
    ]


def test_parar_a_escuta_cancela_as_filas_pendentes(clean_engine: Engine) -> None:
    async def scenario() -> list[str]:
        started = asyncio.Event()
        handled: list[str] = []

        async def handler(payload: dict[str, Any]) -> None:
            handled.append(payload["messageId"])
            started.set()
            await asyncio.Event().wait()  # nunca termina sozinho

        listener = PostgresRealtimeListener(postgres_url(), handler)
        await listener.start()
        await listener.wait_until_listening(WAIT_SECONDS)
        await asyncio.to_thread(_notify_message, clean_engine, "conv-1", "presa")
        await asyncio.to_thread(_notify_message, clean_engine, "conv-1", "na-fila")
        await asyncio.wait_for(started.wait(), WAIT_SECONDS)
        await asyncio.sleep(0.1)
        await asyncio.wait_for(listener.stop(), WAIT_SECONDS)
        return handled

    assert run_async(scenario()) == ["presa"]
