"""Entrega de `notificationState.updated` às conexões desta instancia (SPEC-028, T013;
pesquisa R3; decisão D3).

`MessageFanout.on_notice` entrega aqui o aviso `notificationState` (`userId`,
`conversationId`, `correlationId`), enviado na transação que avançou a marca de leitura,
silenciou ou tirou o silêncio. Em cada instância:

- sem conexão aberta e não vencida da pessoa, nada é lido no banco;
- o estado é lido na hora (contador, marca, silêncio vigente e total), e o evento vai só
  às conexões da própria pessoa, nunca a outros participantes (FR-008);
- quem não participa mais da conversa não recebe nada.

Os avisos de uma pessoa entram na mesma fila, em ordem (`notice_queue_key`): como cada
um lê o estado da hora, o último entregue é o mais novo. A entrega é melhor esforço: o
aparelho busca o valor do servidor ao reconectar. O log `chat_realtime_fanout` leva a
correlação, o tipo do aviso e as quantidades.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from typing import Any

from chat_api.application.member_sync_service import utc_now
from chat_api.application.notification_state_service import (
    NotificationState,
    load_notification_state,
)
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeLogPort
from chat_api.application.ports.repositories import UnitOfWork

NOTICE_NOTIFICATION_STATE = "notificationState"

# Monta o evento `notificationState.updated` a partir do estado.
NotificationStateEventBuilder = Callable[[NotificationState], dict[str, Any]]


class NotificationStateFanout:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        registry: ConnectionRegistry,
        build_event: NotificationStateEventBuilder,
        log: RealtimeLogPort,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._registry = registry
        self._build_event = build_event
        self._log = log
        self._clock = clock

    async def on_notice(self, payload: dict[str, Any]) -> None:
        """Trata o aviso `notificationState`; sem os campos esperados, é ignorado."""

        user_id = payload.get("userId")
        conversation_id = payload.get("conversationId")
        correlation_id = payload.get("correlationId")
        if isinstance(user_id, str) and isinstance(conversation_id, str):
            await self.deliver(
                user_id,
                conversation_id,
                correlation_id if isinstance(correlation_id, str) else None,
            )

    async def deliver(
        self, user_id: str, conversation_id: str, correlation_id: str | None
    ) -> None:
        await self._registry.close_expired(self._clock())
        if not self._registry.open_connections_for([user_id], self._clock()):
            return

        state = await asyncio.to_thread(self._load, user_id, conversation_id)
        if state is None:
            return
        event = self._build_event(state)
        # As conexões são lidas de novo: alguma pode ter fechado durante a leitura.
        connections = self._registry.open_connections_for([user_id], self._clock())
        deliveries = [(connection, event) for connection in connections]
        if not deliveries:
            return
        result = await self._registry.deliver(deliveries)
        self._log.fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(deliveries),
            failures=result.failed,
            notice_type=NOTICE_NOTIFICATION_STATE,
        )

    def _load(self, user_id: str, conversation_id: str) -> NotificationState | None:
        with self._unit_of_work() as repos:
            return load_notification_state(repos, user_id, conversation_id)
