"""Assinatura de presenca no registro das conexoes (SPEC-027, T013).

O indice inverso acompanha a troca da assinatura e a saida da conexao do registro, por
qualquer caminho: fim normal, fechamento do colaborador e conexao vencida.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from chat_realtime import run_async
from fake_websocket import FakeWebSocket

from chat_api.api.schemas.messages import connection_closing_event
from chat_api.application.ports.realtime import RealtimeConnection
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def _registry() -> InMemoryConnectionRegistry:
    return InMemoryConnectionRegistry(
        concurrency=10, timeout_seconds=2, closing_event=connection_closing_event
    )


def _connection(
    user_id: str, expires_at: datetime = NOW + timedelta(minutes=15)
) -> RealtimeConnection:
    return RealtimeConnection(
        connection_id=str(uuid.uuid4()),
        user_id=user_id,
        session_id="sessao-1",
        expires_at=expires_at,
        socket=FakeWebSocket(),
    )


def test_padrao_da_conexao_e_sem_permissao_e_sem_estado_enviado() -> None:
    connection = _connection("u-1")
    assert connection.can_contact_restricted is False
    assert connection.presence_sent == {}


def test_troca_da_assinatura_atualiza_o_indice() -> None:
    registry = _registry()
    viewer = _connection("viewer")
    registry.register(viewer)

    registry.subscribe_presence(viewer, ["a", "b"])
    assert registry.presence_subscribers("a") == [viewer]
    assert registry.has_presence_subscribers("b")

    registry.subscribe_presence(viewer, ["c"])
    assert not registry.has_presence_subscribers("a")
    assert not registry.has_presence_subscribers("b")
    assert registry.presence_subscribers("c") == [viewer]

    registry.subscribe_presence(viewer, [])
    assert not registry.has_presence_subscribers("c")


def test_conexao_fora_do_registro_nao_assina() -> None:
    registry = _registry()
    registry.subscribe_presence(_connection("viewer"), ["a"])
    assert not registry.has_presence_subscribers("a")


def test_saida_do_registro_limpa_a_assinatura() -> None:
    registry = _registry()
    first, second = _connection("v-1"), _connection("v-2")
    for connection in (first, second):
        registry.register(connection)
        registry.subscribe_presence(connection, ["a"])

    registry.unregister(first)
    assert registry.presence_subscribers("a") == [second]


def test_fechar_o_colaborador_e_vencer_a_conexao_limpam_a_assinatura() -> None:
    registry = _registry()
    closed = _connection("v-1")
    expired = _connection("v-2", expires_at=NOW - timedelta(seconds=1))
    for connection in (closed, expired):
        registry.register(connection)
        registry.subscribe_presence(connection, ["a"])

    run_async(registry.close_user("v-1", "userInactivated"))
    run_async(registry.close_expired(NOW))
    assert not registry.has_presence_subscribers("a")
    assert registry.all_connections() == []
