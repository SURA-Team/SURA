"""Distribuicao das fixadas as conexoes desta instancia (SPEC-034, T028; pesquisa R5).

`MessageFanout.on_notice` entrega aqui o aviso `pinnedMessages` (`conversationId`,
`correlationId`), enviado na transacao que mudou as fixadas. Para cada instancia:

- sem conexao aberta e nao vencida, nada e lido no banco;
- os destinatarios sao os participantes vigentes da conversa com conexao aberta nesta
  instancia;
- a lista de cada um e a das fixadas vigentes que ele le, desde a entrada dele
  (DEC-017 q3), a mesma de `Conversation.pinnedMessages`; quem ve a mesma lista recebe o
  mesmo evento;
- sem o perfil dos autores nao ha evento valido: a distribuicao e pulada com log, e o
  aparelho recupera pela `getConversation` ao reconectar (pesquisa R5).

O log `chat_realtime_fanout` leva a correlacao e as quantidades, nunca o texto.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_sync_service import utc_now
from chat_api.application.pinned_message_service import (
    PinnedMessageView,
    pinned_message_views,
    visible_pins,
)
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeLogPort
from chat_api.application.ports.repositories import PinnedMessageRecord, UnitOfWork
from chat_api.application.profile_resolver import ProfileResolver

NOTICE_PINNED_MESSAGES = "pinnedMessages"
PROFILE_UNAVAILABLE = "profileUnavailable"

# Monta o evento `conversation.pinnedMessagesUpdated` com a lista de um destinatario.
PinnedMessagesEventBuilder = Callable[[str, Sequence[PinnedMessageView]], dict[str, Any]]


class PinnedFanout:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        registry: ConnectionRegistry,
        build_event: PinnedMessagesEventBuilder,
        log: RealtimeLogPort,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._registry = registry
        self._build_event = build_event
        self._log = log
        self._clock = clock

    async def on_notice(self, payload: dict[str, Any]) -> None:
        conversation_id = payload.get("conversationId")
        correlation_id = payload.get("correlationId")
        if isinstance(conversation_id, str):
            await self.deliver(
                conversation_id, correlation_id if isinstance(correlation_id, str) else None
            )

    async def deliver(self, conversation_id: str, correlation_id: str | None) -> None:
        await self._registry.close_expired(self._clock())
        online = self._registry.user_ids_with_open_connections(self._clock())
        if not online:
            return

        recipients, pins = await asyncio.to_thread(self._load, conversation_id, online)
        if not recipients:
            return

        try:
            views = await asyncio.to_thread(
                pinned_message_views,
                pins,
                self._profiles,
                access_token=None,
                correlation_id=correlation_id,
            )
        except DependencyUnavailableError:
            self._log.fanout_skipped(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                reason=PROFILE_UNAVAILABLE,
            )
            return
        by_message = {view.record.message.id: view for view in views}

        events: dict[tuple[str, ...], dict[str, Any]] = {}
        event_for_user: dict[str, dict[str, Any]] = {}
        for user_id, joined_at in recipients.items():
            visible = [by_message[record.message.id] for record in visible_pins(pins, joined_at)]
            key = tuple(view.record.message.id for view in visible)
            if key not in events:
                events[key] = self._build_event(conversation_id, visible)
            event_for_user[user_id] = events[key]

        connections = self._registry.open_connections_for(sorted(recipients), self._clock())
        deliveries = [(connection, event_for_user[connection.user_id]) for connection in connections]
        result = await self._registry.deliver(deliveries)
        self._log.fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(deliveries),
            failures=result.failed,
        )

    def _load(
        self, conversation_id: str, online: set[str]
    ) -> tuple[dict[str, datetime], list[PinnedMessageRecord]]:
        with self._unit_of_work() as repos:
            recipients = repos.pinned_messages.current_viewers_among(
                conversation_id, sorted(online)
            )
            if not recipients:
                return {}, []
            pins = repos.pinned_messages.list_current(conversation_id)
        return recipients, pins
