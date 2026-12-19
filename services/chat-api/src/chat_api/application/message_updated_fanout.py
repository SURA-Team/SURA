"""Distribuicao do `message.updated` as conexoes desta instancia (SPEC-031, T016; pesquisa
R6 e R8).

A escuta do `chat_realtime` entrega o aviso `messageUpdated` (edicao ou exclusao) pela
entrada do despacho de `MessageFanout.on_notice`. Aqui:

- sem conexao local aberta, nada e lido no banco, como no `message.created`;
- le a mensagem como ficou e escolhe, entre os usuarios com conexao aberta, os
  participantes vigentes que entraram ate o envio dela (`joined_at <= created_at`): quem
  entrou depois nao ve a mensagem (DEC-017 q3). Inclui as outras conexoes de quem fez a
  mudanca (FR-007);
- monta o evento por destinatario, com a montagem da resposta REST: o autor recebe
  `clientMessageId` e `editableUntil`, os demais nao; a excluida vai so com o aviso;
- a mensagem editada leva a previa de link como ficou (SPEC-032, N12); a excluida, nenhuma,
  porque a montagem dela usa a lista fechada da SPEC-031;
- SPEC-030 (T051): a mensagem que abre thread leva `thread` com todas as respostas nao
  excluidas (pesquisa R5: a contagem do evento nao filtra pelo periodo de quem recebe); a
  que cita leva `replyTo` pelos periodos de cada destinatario;
- registra o log `chat_realtime_fanout` com o tipo do aviso, sem o texto.

O aviso so chega depois do commit e na ordem dos commits (pesquisa da SPEC-024, R2): as
mudancas da mesma mensagem chegam em ordem. A entrega e melhor esforco; a recuperacao e a
pagina mais recente da conversa aberta, ao reconectar (R6).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import datetime
from typing import Any, Protocol

from chat_api.application.errors import DependencyUnavailableError
from chat_api.application.member_sync_service import utc_now
from chat_api.application.message_service import profile_or_unavailable
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeLogPort
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.application.profile_resolver import ChatProfile, ProfileResolver
from chat_api.application.reply_views import (
    WHOLE_CONVERSATION,
    quote_author_ids,
    quotes_by_recipient,
)
from chat_api.domain.link_preview import AttachedLinkPreview
from chat_api.domain.message import Message
from chat_api.domain.reply import ReplyQuote, ThreadSummary

NOTICE_MESSAGE_UPDATED = "messageUpdated"
PROFILE_UNAVAILABLE = "profileUnavailable"

class MessageUpdatedEventBuilder(Protocol):
    """Monta o evento `message.updated`; o booleano diz se e para as conexoes do autor, o
    quarto argumento e a previa de link ligada a mensagem (SPEC-032), ou nenhuma, e os
    nomeados sao a citacao e o resumo da thread (SPEC-030)."""

    def __call__(
        self,
        message: Message,
        author: ChatProfile,
        with_client_message_id: bool,
        link_preview: AttachedLinkPreview | None = None,
        *,
        reply_to: ReplyQuote | None = None,
        reply_to_author: ChatProfile | None = None,
        thread: ThreadSummary | None = None,
    ) -> dict[str, Any]: ...


class MessageUpdatedFanout:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        profiles: ProfileResolver,
        registry: ConnectionRegistry,
        build_event: MessageUpdatedEventBuilder,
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
        """Trata o aviso `messageUpdated`; sem os identificadores, e ignorado."""

        conversation_id = payload.get("conversationId")
        message_id = payload.get("messageId")
        correlation_id = payload.get("correlationId")
        if isinstance(conversation_id, str) and isinstance(message_id, str):
            await self.deliver(
                conversation_id,
                message_id,
                correlation_id if isinstance(correlation_id, str) else None,
            )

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
        message, recipients, link_preview, quotes, thread = loaded
        if not recipients:
            return

        try:
            profiles = await asyncio.to_thread(
                self._profiles.resolve,
                list(
                    dict.fromkeys(
                        [message.author_user_id, *quote_author_ids(quotes.values())]
                    )
                ),
                access_token=None,
                correlation_id=correlation_id,
            )
        except DependencyUnavailableError:
            # Sem o perfil do autor nao ha evento valido; o aparelho recupera ao reconectar.
            self._log.fanout_skipped(
                correlation_id=correlation_id,
                conversation_id=conversation_id,
                reason=PROFILE_UNAVAILABLE,
            )
            return
        author = profile_or_unavailable(message.author_user_id, profiles)

        connections = self._registry.open_connections_for(sorted(recipients), self._clock())
        # Um evento por forma (autor ou nao; citacao visivel, indisponivel ou nenhuma).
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
                    reply_to=quote,
                    reply_to_author=(
                        profile_or_unavailable(quote.author_user_id, profiles)
                        if quote is not None and quote.author_user_id is not None
                        else None
                    ),
                    thread=thread,
                )
            return events[key]

        deliveries = [(connection, event_for(connection.user_id)) for connection in connections]
        result = await self._registry.deliver(deliveries)
        self._log.fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(deliveries),
            failures=result.failed,
            notice_type=NOTICE_MESSAGE_UPDATED,
        )

    def _load(
        self, conversation_id: str, message_id: str, online: set[str]
    ) -> (
        tuple[
            Message,
            set[str],
            AttachedLinkPreview | None,
            dict[str, ReplyQuote],
            ThreadSummary | None,
        ]
        | None
    ):
        with self._unit_of_work() as repos:
            message = repos.messages.get(message_id)
            if message is None or message.conversation_id != conversation_id:
                return None
            recipients = repos.realtime.current_participants_joined_by(
                conversation_id, sorted(online), message.created_at
            )
            link_preview = (
                repos.link_previews.for_messages([message.id]).get(message.id)
                if recipients and not message.is_deleted
                else None
            )
            quotes = quotes_by_recipient(repos, message, recipients)[1] if recipients else {}
            thread = None
            if recipients and message.thread_root_id is None:
                thread = repos.messages.thread_summaries(
                    conversation_id, [message.id], WHOLE_CONVERSATION
                ).get(message.id)
        return message, recipients, link_preview, quotes, thread
