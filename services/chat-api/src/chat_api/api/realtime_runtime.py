"""Partes da conexao em tempo real que vivem enquanto a instancia vive (SPEC-024, R2, R12).

Montadas no `lifespan` do `main.py`: o registro das conexoes desta instancia, a escuta
`LISTEN chat_realtime`, que entrega cada aviso a distribuicao, e a verificacao periodica
que fecha as conexoes vencidas com `connection.closing` `expired`, a cada
`CHAT_REALTIME_EXPIRY_CHECK_SECONDS`.
"""

from __future__ import annotations

import asyncio
import contextlib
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
from chat_api.api.schemas.saved_messages import pinned_messages_event
from chat_api.application.member_sync_service import utc_now
from chat_api.application.message_fanout import MessageFanout
from chat_api.application.message_updated_fanout import MessageUpdatedFanout
from chat_api.application.notification_state_fanout import NotificationStateFanout
from chat_api.application.pinned_fanout import PinnedFanout
from chat_api.application.profile_resolver import ProfileResolver
from chat_api.application.reaction_fanout import ReactionFanout
from chat_api.application.receipt_fanout import ReceiptFanout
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
    _expiry_task: asyncio.Task[None] | None = field(default=None, repr=False)

    async def start(self) -> None:
        await self.listener.start()
        if self._expiry_task is None:
            self._expiry_task = asyncio.create_task(
                self._expiry_loop(), name="chat-realtime-expiry"
            )

    async def stop(self) -> None:
        task, self._expiry_task = self._expiry_task, None
        if task is not None:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        await self.listener.stop()

    async def _expiry_loop(self) -> None:
        while True:
            await asyncio.sleep(self.expiry_check_seconds)
            await self.registry.close_expired(utc_now())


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
    listener = PostgresRealtimeListener(
        database_url or settings.database_url, fanout.on_notice, log=log
    )
    return RealtimeRuntime(
        registry=registry,
        log=log,
        fanout=fanout,
        listener=listener,
        expiry_check_seconds=settings.realtime_expiry_check_seconds,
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
