"""Distribuicao das mensagens novas as conexoes desta instancia (SPEC-024, pesquisa R2, R5).

A escuta do aviso `chat_realtime` chama `on_notice` a cada aviso: os de uma conversa em
ordem, um de cada vez, e os de conversas diferentes ao mesmo tempo (fila por conversa):

- `message`: se a instancia tem conexoes abertas de usuarios da conversa, le a mensagem e
  os participantes vigentes uma vez, monta o evento `message.created` (com e sem
  `clientMessageId`, que so vai as conexoes do autor) e entrega pelo registro. As
  conexoes vencidas sao fechadas antes. Sem conexao local, nada e lido no banco;
- `closeUser`: fecha as conexoes do colaborador nesta instancia, com `connection.closing`.
- `messageUpdated` (SPEC-031): entregue a `message_updated_fanout.py`.
- `notificationState` (SPEC-028): entregue a `notification_state_fanout.py`.
- `receipts` (SPEC-025): entregue a `receipt_fanout.py`. O `message.created` as conexoes
  do autor leva `deliveryStatus: sent` na conversa 1 pra 1 e no grupo (data-model).

A entrega e melhor esforco: o que nao chegar volta pela recuperacao do aparelho com
`afterSeq` (pesquisa R5). O log `chat_realtime_fanout` leva a correlacao do aviso e as
quantidades, nunca o texto nem o identificador completo da conexao.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from typing import TYPE_CHECKING, Any, Protocol

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_sync_service import utc_now
from chat_api.application.message_service import profile_or_unavailable
from chat_api.application.message_updated_fanout import (
    NOTICE_MESSAGE_UPDATED,
    MessageUpdatedFanout,
)
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeLogPort
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.application.receipt_fanout import NOTICE_RECEIPTS, ReceiptFanout
from chat_api.application.reply_views import quote_author_ids, quotes_by_recipient
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.message import Message
from chat_api.domain.receipts import DeliveryStatus, conversation_has_receipts
from chat_api.domain.reply import ReplyQuote

if TYPE_CHECKING:
    from chat_api.application.notification_state_fanout import NotificationStateFanout
    from chat_api.application.pinned_fanout import PinnedFanout
    from chat_api.application.reaction_fanout import ReactionFanout

NOTICE_MESSAGE = "message"
NOTICE_CLOSE_USER = "closeUser"
PROFILE_UNAVAILABLE = "profileUnavailable"

class MessageEventBuilder(Protocol):
    """Monta o evento `message.created`; o booleano diz se leva o `clientMessageId`, o
    quarto argumento e a previa de link ligada a mensagem (SPEC-032), ou nenhuma, e
    `delivery_status` vai so as conexoes do autor (SPEC-025)."""

    def __call__(
        self,
        message: Message,
        author: ChatProfile,
        with_client_message_id: bool,
        link_preview: AttachedLinkPreview | None = None,
        *,
        delivery_status: DeliveryStatus | None = None,
        reply_to: ReplyQuote | None = None,
        reply_to_author: ChatProfile | None = None,
    ) -> dict[str, Any]: ...


class MessageFanout:
    # SPEC-034: distribuicao das fixadas, ligada pelo `realtime_runtime` (aviso
    # `pinnedMessages`).
    pinned: PinnedFanout | None = None
    # SPEC-030: distribuicao das reacoes (aviso `reactionsUpdated`), ligada pelo
    # `realtime_runtime`.
    reactions: ReactionFanout | None = None
    # SPEC-028: contador e silencio, ligado pelo `realtime_runtime` (aviso
    # `notificationState`).
    notification_state: NotificationStateFanout | None = None

    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        registry: ConnectionRegistry,
        build_event: MessageEventBuilder,
        log: RealtimeLogPort,
        clock: Callable[[], datetime] = utc_now,
        updated: MessageUpdatedFanout | None = None,
        receipts: ReceiptFanout | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._profiles = profiles
        self._registry = registry
        self._build_event = build_event
        self._log = log
        self._clock = clock
        self._updated = updated
        self._receipts = receipts

    async def on_notice(self, payload: dict[str, Any]) -> None:
        """Trata um aviso da escuta; tipo desconhecido e ignorado."""

        notice_type = payload.get("type")
        correlation_id = _optional_str(payload.get("correlationId"))
        if notice_type == NOTICE_MESSAGE:
            conversation_id = payload.get("conversationId")
            message_id = payload.get("messageId")
            if isinstance(conversation_id, str) and isinstance(message_id, str):
                await self.deliver(conversation_id, message_id, correlation_id)
        elif notice_type == NOTICE_CLOSE_USER:
            user_id = payload.get("userId")
            reason = payload.get("reason")
            if isinstance(user_id, str) and isinstance(reason, str):
                await self._registry.close_user(user_id, reason)
        elif notice_type == "pinnedMessages" and self.pinned is not None:
            await self.pinned.on_notice(payload)
        elif notice_type == NOTICE_MESSAGE_UPDATED and self._updated is not None:
            await self._updated.on_notice(payload)
        elif notice_type == NOTICE_RECEIPTS and self._receipts is not None:
            await self._receipts.on_notice(payload)
        elif notice_type == "reactionsUpdated" and self.reactions is not None:
            await self.reactions.on_notice(payload)
        elif notice_type == "notificationState" and self.notification_state is not None:
            await self.notification_state.on_notice(payload)

    async def deliver(
        self, conversation_id: str, message_id: str, correlation_id: str | None
    ) -> None:
        await self._registry.close_expired(self._clock())
        online = self._registry.user_ids_with_open_connections(self._clock())
        if not online:
            return

        loaded = await asyncio.to_thread(self._load, conversation_id, message_id, online)
        if loaded is None:
            return
        message, recipients, link_preview, delivery_status, quotes = loaded
        if not recipients:
            return

        quote_authors = quote_author_ids(quotes.values())
        try:
            profiles = await asyncio.to_thread(
                self._profiles.resolve,
                list(dict.fromkeys([message.author_user_id, *quote_authors])),
                access_token=None,
                correlation_id=correlation_id,
            )
        except DependencyUnavailableError:
            # Sem o perfil do autor nao ha evento valido; o aparelho recupera pelo `seq`.
            self._log.fanout_skipped(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                reason=PROFILE_UNAVAILABLE,
            )
            return
        author = profile_or_unavailable(message.author_user_id, profiles)

        connections = self._registry.open_connections_for(sorted(recipients), self._clock())
        # SPEC-030 (T051): a citacao depende dos periodos de quem recebe (DEC-017 q3); o
        # evento e montado uma vez por forma da citacao, nao por conexao.
        # A chave e a forma: sem citacao, citacao visivel ou indisponivel.
        events: dict[tuple[bool, bool | None], dict[str, Any]] = {}

        def event_for(user_id: str) -> dict[str, Any]:
            is_author = user_id == message.author_user_id
            quote = quotes.get(user_id)
            key = (is_author, quote.unavailable if quote is not None else None)
            if key not in events:
                events[key] = self._build_event(
                    message,
                    author,
                    is_author,
                    link_preview,
                    delivery_status=delivery_status if is_author else None,
                    reply_to=quote,
                    reply_to_author=(
                        profile_or_unavailable(quote.author_user_id, profiles)
                        if quote is not None and quote.author_user_id is not None
                        else None
                    ),
                )
            return events[key]

        deliveries = [(connection, event_for(connection.user_id)) for connection in connections]
        result = await self._registry.deliver(deliveries)
        self._log.fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(deliveries),
            failures=result.failed,
        )

    def _load(
        self, conversation_id: str, message_id: str, online: set[str]
    ) -> (
        tuple[
            Message,
            set[str],
            AttachedLinkPreview | None,
            DeliveryStatus | None,
            dict[str, ReplyQuote],
        ]
        | None
    ):
        with self._unit_of_work() as repos:
            message = repos.messages.get(message_id)
            if message is None or message.conversation_id != conversation_id:
                return None
            recipients = repos.realtime.current_participants_among(
                conversation_id, sorted(online)
            )
            link_preview = (
                repos.link_previews.for_messages([message.id]).get(message.id)
                if recipients
                else None
            )
            # SPEC-025: as outras conexoes do autor recebem `sent`, como a resposta do envio.
            delivery_status = None
            if message.author_user_id in recipients:
                conversation = repos.conversations.get(conversation_id)
                if conversation is not None and conversation_has_receipts(
                    conversation.shape.type
                ):
                    delivery_status = DeliveryStatus.SENT
            quotes = quotes_by_recipient(repos, message, recipients)[1] if recipients else {}
        return message, recipients, link_preview, delivery_status, quotes


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) else None
