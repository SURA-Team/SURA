"""Registro das conexoes em tempo real na memoria da instancia (pesquisa R12).

Cada instancia guarda as conexoes que aceitou, por usuario. A entrega e em paralelo, ate
`CHAT_REALTIME_FANOUT_CONCURRENCY` envios ao mesmo tempo, cada um com o timeout de
`CHAT_REALTIME_FANOUT_TIMEOUT_SECONDS`; a conexao que falha e fechada e sai do registro
(pesquisa R5). Tudo roda no laco de eventos da instancia.

As conversas sao distribuidas ao mesmo tempo (fila por conversa da escuta). Por isso a
conexao sai do registro antes da primeira espera: quem chega depois ja nao a encontra, e
ela nao e fechada nem avisada duas vezes.

Presenca (SPEC-027, data-model, "Assinatura de presenca"): o registro guarda tambem o
indice inverso, do colega assinado para as conexoes que o assinam, para a entrega do
aviso `presence` nao percorrer todas as conexoes. A conexao que sai do registro sai do
indice junto.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any

from chat_api.application.ports.realtime import DeliveryResult, RealtimeConnection
from chat_api.domain.realtime import CloseReason, is_connection_expired
from chat_api.infrastructure.realtime.realtime_log import RealtimeLog

# Codigos de fechamento do WebSocket (RFC 6455): normal e falha do servidor.
CLOSE_NORMAL = 1000
CLOSE_SERVER_ERROR = 1011
SEND_FAILURE = "sendFailure"


class InMemoryConnectionRegistry:
    """Conexoes abertas desta instancia."""

    def __init__(
        self,
        *,
        concurrency: int,
        timeout_seconds: float,
        closing_event: Callable[[str], dict[str, Any]],
        log: RealtimeLog | None = None,
    ) -> None:
        self._concurrency = concurrency
        self._timeout = timeout_seconds
        self._closing_event = closing_event
        self._log = log or RealtimeLog()
        self._by_user: dict[str, dict[str, RealtimeConnection]] = {}
        # Colega assinado -> conexoes que o assinam (por `connection_id`).
        self._subscribers: dict[str, dict[str, RealtimeConnection]] = {}
        # Conexao -> colegas que ela assina.
        self._subscriptions: dict[str, tuple[str, ...]] = {}

    def register(self, connection: RealtimeConnection) -> None:
        self._by_user.setdefault(connection.user_id, {})[connection.connection_id] = connection

    def unregister(self, connection: RealtimeConnection) -> None:
        self._forget_subscription(connection)
        connections = self._by_user.get(connection.user_id)
        if connections is None:
            return
        connections.pop(connection.connection_id, None)
        if not connections:
            del self._by_user[connection.user_id]

    def is_registered(self, connection: RealtimeConnection) -> bool:
        return connection.connection_id in self._by_user.get(connection.user_id, {})

    def all_connections(self) -> list[RealtimeConnection]:
        """Todas as conexoes registradas, para o batimento da presenca."""

        return [c for connections in self._by_user.values() for c in connections.values()]

    def subscribe_presence(
        self, connection: RealtimeConnection, user_ids: Sequence[str]
    ) -> None:
        """Troca a assinatura de presenca da conexao; a lista vazia cancela."""

        self._forget_subscription(connection)
        if not self.is_registered(connection):
            return
        self._subscriptions[connection.connection_id] = tuple(user_ids)
        for user_id in user_ids:
            self._subscribers.setdefault(user_id, {})[connection.connection_id] = connection

    def presence_subscribers(self, user_id: str) -> list[RealtimeConnection]:
        return list(self._subscribers.get(user_id, {}).values())

    def has_presence_subscribers(self, user_id: str) -> bool:
        return bool(self._subscribers.get(user_id))

    def _forget_subscription(self, connection: RealtimeConnection) -> None:
        for user_id in self._subscriptions.pop(connection.connection_id, ()):
            subscribers = self._subscribers.get(user_id)
            if subscribers is None:
                continue
            subscribers.pop(connection.connection_id, None)
            if not subscribers:
                del self._subscribers[user_id]
        connection.presence_sent = {}

    def count(self) -> int:
        return sum(len(connections) for connections in self._by_user.values())

    def user_ids_with_open_connections(self, now: datetime) -> set[str]:
        return {
            user_id
            for user_id, connections in self._by_user.items()
            if any(not is_connection_expired(c.expires_at, now) for c in connections.values())
        }

    def open_connections_for(
        self, user_ids: Sequence[str], now: datetime
    ) -> list[RealtimeConnection]:
        return [
            connection
            for user_id in dict.fromkeys(user_ids)
            for connection in list(self._by_user.get(user_id, {}).values())
            if not is_connection_expired(connection.expires_at, now)
        ]

    async def deliver(
        self, deliveries: Sequence[tuple[RealtimeConnection, dict[str, Any]]]
    ) -> DeliveryResult:
        if not deliveries:
            return DeliveryResult(delivered=0, failed=0)
        semaphore = asyncio.Semaphore(self._concurrency)

        async def send(connection: RealtimeConnection, event: dict[str, Any]) -> bool:
            async with semaphore:
                try:
                    await asyncio.wait_for(connection.socket.send_json(event), self._timeout)
                except Exception:  # noqa: BLE001 - qualquer falha fecha a conexao
                    await self._drop(connection, CLOSE_SERVER_ERROR, SEND_FAILURE)
                    return False
                return True

        results = await asyncio.gather(*(send(c, e) for c, e in deliveries))
        delivered = sum(1 for ok in results if ok)
        return DeliveryResult(delivered=delivered, failed=len(results) - delivered)

    async def close_user(self, user_id: str, reason: str) -> int:
        connections = list(self._by_user.pop(user_id, {}).values())
        for connection in connections:
            self._forget_subscription(connection)
        await asyncio.gather(*(self._close_with_event(c, reason) for c in connections))
        return len(connections)

    async def close_expired(self, now: datetime) -> int:
        expired = [
            connection
            for connections in list(self._by_user.values())
            for connection in list(connections.values())
            if is_connection_expired(connection.expires_at, now)
        ]
        for connection in expired:
            self.unregister(connection)
        await asyncio.gather(
            *(self._close_with_event(c, CloseReason.EXPIRED.value) for c in expired)
        )
        return len(expired)

    async def _close_with_event(self, connection: RealtimeConnection, reason: str) -> None:
        """Avisa o motivo (melhor esforco) e fecha; quem chama ja a tirou do registro."""

        # O aparelho trata o fechamento sem aviso como queda.
        with contextlib.suppress(Exception):
            await asyncio.wait_for(
                connection.socket.send_json(self._closing_event(reason)), self._timeout
            )
        await self._close_socket(connection, CLOSE_NORMAL)
        self._log.connection_closed(
            correlation_id=connection.correlation_id,
            connection_id=connection.connection_id,
            reason=reason,
        )

    async def _drop(self, connection: RealtimeConnection, code: int, reason: str) -> None:
        if not self.is_registered(connection):
            # Outra entrega ou um fechamento ja cuidou dela.
            return
        self.unregister(connection)
        await self._close_socket(connection, code)
        self._log.connection_closed(
            correlation_id=connection.correlation_id,
            connection_id=connection.connection_id,
            reason=reason,
        )

    async def _close_socket(self, connection: RealtimeConnection, code: int) -> None:
        # O socket ja pode estar fechado.
        with contextlib.suppress(Exception):
            await asyncio.wait_for(connection.socket.close(code=code), self._timeout)
