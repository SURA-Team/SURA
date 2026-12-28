"""Registro das conexoes com a distribuicao de varias conversas ao mesmo tempo (SPEC-024, R5).

Com a fila por conversa da escuta, duas distribuicoes podem fechar a mesma conexao ao
mesmo tempo. A conexao sai do registro antes da primeira espera, e por isso o aparelho
recebe um so `connection.closing` e o socket e fechado uma vez.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

from chat_realtime import run_async
from fake_websocket import FakeWebSocket

from chat_api.api.schemas.messages import connection_closing_event
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.domain.realtime import CloseReason
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


class _CountingSocket(FakeWebSocket):
    def __init__(self, **kwargs: object) -> None:
        super().__init__(**kwargs)  # type: ignore[arg-type]
        self.close_calls = 0

    async def close(self, code: int = 1000) -> None:
        self.close_calls += 1
        await super().close(code)


def _registry() -> InMemoryConnectionRegistry:
    return InMemoryConnectionRegistry(
        concurrency=50, timeout_seconds=2, closing_event=connection_closing_event
    )


def _connection(user_id: str, socket: FakeWebSocket, expires_at: datetime) -> RealtimeConnection:
    return RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id=user_id,
        session_id="sessao-1",
        expires_at=expires_at,
        socket=socket,
    )


def test_duas_conferencias_do_prazo_ao_mesmo_tempo_fecham_a_conexao_uma_vez() -> None:
    registry = _registry()
    socket = _CountingSocket(delay_seconds=0.05)
    registry.register(_connection("u-1", socket, NOW - timedelta(seconds=1)))

    async def scenario() -> list[int]:
        return list(
            await asyncio.gather(registry.close_expired(NOW), registry.close_expired(NOW))
        )

    assert sorted(run_async(scenario())) == [0, 1]
    assert len(socket.events("connection.closing")) == 1
    assert socket.close_calls == 1
    assert registry.count() == 0


def test_inativacao_tira_as_conexoes_do_registro_antes_de_avisar() -> None:
    registry = _registry()
    socket = _CountingSocket(delay_seconds=0.05)
    registry.register(_connection("u-1", socket, NOW + timedelta(minutes=15)))

    async def scenario() -> tuple[int, set[str]]:
        closing = asyncio.ensure_future(
            registry.close_user("u-1", CloseReason.USER_INACTIVATED.value)
        )
        await asyncio.sleep(0)  # o fechamento comecou e espera o envio do aviso
        online = registry.user_ids_with_open_connections(NOW)
        return await closing, online

    closed, online_while_closing = run_async(scenario())

    assert closed == 1
    assert online_while_closing == set()
    assert len(socket.events("connection.closing")) == 1
    assert socket.close_calls == 1


def test_falha_em_duas_entregas_ao_mesmo_tempo_fecha_a_conexao_uma_vez() -> None:
    registry = _registry()
    socket = _CountingSocket(fail=True)
    connection = _connection("u-1", socket, NOW + timedelta(minutes=15))
    registry.register(connection)
    event = {"type": "message.created", "data": {}}

    async def scenario() -> list[int]:
        results = await asyncio.gather(
            registry.deliver([(connection, event)]), registry.deliver([(connection, event)])
        )
        return [result.failed for result in results]

    assert run_async(scenario()) == [1, 1]
    assert socket.close_calls == 1
    assert registry.count() == 0
