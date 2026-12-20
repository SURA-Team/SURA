"""Partes da conexao em tempo real que vivem enquanto a instancia vive (SPEC-024, R2, R12).

Montadas no `lifespan` do `main.py`: o registro das conexoes desta instancia, a escuta
`LISTEN chat_realtime`, que entrega cada aviso a distribuicao, e a verificacao periodica
que fecha as conexoes vencidas com `connection.closing` `expired`, a cada
`CHAT_REALTIME_EXPIRY_CHECK_SECONDS`.

Presenca (SPEC-027, pesquisa R2 a R4): o identificador da instancia, o batimento que
regrava as conexoes abertas, a varredura das linhas vencidas e, no desligamento
ordenado, as linhas da instancia em carencia antes de parar. A escuta entrega o aviso
`presence` a presenca, pelo roteador, e os demais a distribuicao de mensagens.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial

from sqlalchemy.orm import Session, sessionmaker

from chat_api.api.schemas.messages import (
    connection_closing_event,
    message_created_event,
    message_updated_event,
    reactions_updated_event,
    receipt_updated_event,
)
from chat_api.api.schemas.notifications import notification_state_updated_event
from chat_api.api.schemas.presence import presence_updated_event
from chat_api.api.schemas.saved_messages import pinned_messages_event
from chat_api.application.member_sync_service import utc_now
from chat_api.application.message_fanout import MessageFanout
from chat_api.application.message_updated_fanout import MessageUpdatedFanout
from chat_api.application.notification_state_fanout import NotificationStateFanout
from chat_api.application.pinned_fanout import PinnedFanout
from chat_api.application.presence_service import PresenceService
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.reaction_fanout import ReactionFanout
from chat_api.application.realtime_notice_router import RealtimeNoticeRouter
from chat_api.application.receipt_fanout import ReceiptFanout
from chat_api.infrastructure.clients.restricted_profile_lookup import (
    ProfileRestrictedLookup,
)
from chat_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from chat_api.infrastructure.realtime.connection_registry import (
    InMemoryConnectionRegistry,
)
from chat_api.infrastructure.realtime.postgres_notifier import PostgresRealtimeListener
from chat_api.infrastructure.realtime.realtime_log import RealtimeLog
from chat_api.settings import ChatSettings


@dataclass
class RealtimeRuntime:
    registry: InMemoryConnectionRegistry
    log: RealtimeLog
    fanout: MessageFanout
    listener: PostgresRealtimeListener
    expiry_check_seconds: float
    presence: PresenceService
    presence_heartbeat_seconds: float
    presence_sweep_seconds: float
    _tasks: list[asyncio.Task[None]] = field(default_factory=list, repr=False)

    async def start(self) -> None:
        await self.listener.start()
        if not self._tasks:
            self._tasks = [
                asyncio.create_task(self._expiry_loop(), name="chat-realtime-expiry"),
                asyncio.create_task(self._heartbeat_loop(), name="chat-presence-heartbeat"),
                asyncio.create_task(self._sweep_loop(), name="chat-presence-sweep"),
            ]

    async def stop(self) -> None:
        tasks, self._tasks = self._tasks, []
        for task in tasks:
            task.cancel()
        for task in tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        # Desligamento ordenado: as conexoes desta instancia vao a carencia, e os
        # aparelhos reconectam em outra sem piscar (pesquisa R3).
        try:
            await asyncio.to_thread(self.presence.shutdown)
        except Exception as exc:  # noqa: BLE001 - as linhas vencem sozinhas
            self.log.presence_failure(step="shutdown", error_type=type(exc).__name__)
        await self.listener.stop()

    async def _expiry_loop(self) -> None:
        while True:
            await asyncio.sleep(self.expiry_check_seconds)
            await self.registry.close_expired(utc_now())

    async def _heartbeat_loop(self) -> None:
        while True:
            await asyncio.sleep(self.presence_heartbeat_seconds)
            await self._run_presence_step("heartbeat", self.presence.heartbeat)

    async def _sweep_loop(self) -> None:
        while True:
            await asyncio.sleep(self.presence_sweep_seconds)
            await self._run_presence_step("sweep", self.presence.sweep)

    async def _run_presence_step(self, step: str, function: Callable[[], object]) -> None:
        """Falha do banco fica no log e o passo tenta de novo no ciclo seguinte (R2)."""

        try:
            await asyncio.to_thread(function)
        except Exception as exc:  # noqa: BLE001 - o laco nao para
            self.log.presence_failure(step=step, error_type=type(exc).__name__)


def build_realtime_runtime(
    settings: ChatSettings,
    session_factory: sessionmaker[Session],
    profiles: ProfileResolver,
    *,
    database_url: str | None = None,
) -> RealtimeRuntime:
    """Monta o tempo real da instancia; `database_url` padrao e o `DATABASE_URL`."""

    log = RealtimeLog(env=settings.sura_env)
    registry = InMemoryConnectionRegistry(
        concurrency=settings.realtime_fanout_concurrency,
        timeout_seconds=settings.realtime_fanout_timeout_seconds,
        closing_event=connection_closing_event,
        log=log,
    )
    fanout = MessageFanout(
        PostgresUnitOfWork(session_factory),
        profiles,
        registry,
        partial(message_created_event, edit_window_seconds=settings.message_edit_window_seconds),
        log,
        updated=build_message_updated_fanout(settings, session_factory, profiles, registry, log),
        # SPEC-025 (T031): o aviso `receipts` vira `receipt.updated` so as conexoes do autor.
        receipts=ReceiptFanout(
            PostgresUnitOfWork(session_factory), registry, receipt_updated_event, log
        ),
    )
    # SPEC-034: o aviso `pinnedMessages` chega pela mesma escuta.
    fanout.pinned = PinnedFanout(
        PostgresUnitOfWork(session_factory), profiles, registry, pinned_messages_event, log
    )
    # SPEC-030 (T023): o aviso `reactionsUpdated` vira `message.reactionsUpdated`.
    fanout.reactions = ReactionFanout(
        PostgresUnitOfWork(session_factory), registry, reactions_updated_event, log
    )
    # SPEC-028 (T013): o aviso `notificationState` vira `notificationState.updated` so as
    # conexoes da propria pessoa.
    fanout.notification_state = NotificationStateFanout(
        PostgresUnitOfWork(session_factory), registry, notification_state_updated_event, log
    )
    # SPEC-027: presenca das conexoes desta instancia.
    presence = PresenceService(
        PostgresUnitOfWork(session_factory),
        registry,
        ProfileRestrictedLookup(profiles),
        presence_updated_event,
        log,
        ttl_seconds=settings.presence_ttl_seconds,
        grace_seconds=settings.presence_grace_seconds,
    )
    router = RealtimeNoticeRouter(fanout.on_notice, presence.on_notice)
    listener = PostgresRealtimeListener(
        database_url or settings.database_url, router.on_notice, log=log
    )
    return RealtimeRuntime(
        registry=registry,
        log=log,
        fanout=fanout,
        listener=listener,
        expiry_check_seconds=settings.realtime_expiry_check_seconds,
        presence=presence,
        presence_heartbeat_seconds=settings.presence_heartbeat_seconds,
        presence_sweep_seconds=settings.presence_sweep_seconds,
    )


def build_message_updated_fanout(
    settings: ChatSettings,
    session_factory: sessionmaker[Session],
    profiles: ProfileResolver,
    registry: InMemoryConnectionRegistry,
    log: RealtimeLog,
) -> MessageUpdatedFanout:
    """Distribuicao do `message.updated` (SPEC-031, T016), com a janela de `editableUntil`."""

    return MessageUpdatedFanout(
        PostgresUnitOfWork(session_factory),
        profiles,
        registry,
        partial(message_updated_event, edit_window_seconds=settings.message_edit_window_seconds),
        log,
    )
