"""Distribuicao do `message.reactionsUpdated` as conexoes desta instancia (SPEC-030, T023;
pesquisa R2; plano, N2).

`MessageFanout.on_notice` entrega aqui o aviso `reactionsUpdated` (`conversationId`,
`messageId`, `actorUserId`, `emoji`), enviado na transacao que gravou a reacao. Aqui:

- sem conexao local aberta, nada e lido no banco;
- le a mensagem e escolhe, entre os usuarios com conexao aberta, os participantes
  vigentes que entraram ate o envio dela (`joined_at <= created_at`, DEC-017 q3),
  inclusive as outras conexoes de quem reagiu;
- a mensagem excluida ou expurgada nao gera evento (pesquisa R9);
- o evento e o mesmo para todos: as contagens, sem `reactedByMe`, e quem mudou (`actor`);
  o aparelho de quem reagiu acerta `reactedByMe` pelo `actor`;
- registra o log `chat_realtime_fanout` com o tipo do aviso, sem o emoji.

O aviso so chega depois do commit e, pela fila da conversa, na ordem dos commits: as
mudancas da mesma mensagem chegam em ordem. A recuperacao, ao reconectar, e a pagina mais
recente da conversa aberta, que traz `reactions` (R2).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any

from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeLogPort
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.reaction import ReactionCount, order_counts

NOTICE_REACTIONS = "reactionsUpdated"

# Monta o evento a partir da conversa, da mensagem, das contagens em ordem, de quem mudou
# e do emoji que ficou (nulo ao retirar).
ReactionsEventBuilder = Callable[
    [str, str, Sequence[ReactionCount], str, str | None], dict[str, Any]
]


class ReactionFanout:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        registry: ConnectionRegistry,
        build_event: ReactionsEventBuilder,
        log: RealtimeLogPort,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._registry = registry
        self._build_event = build_event
        self._log = log
        self._clock = clock

    async def on_notice(self, payload: dict[str, Any]) -> None:
        """Trata o aviso `reactionsUpdated`; sem os identificadores, e ignorado."""

        conversation_id = payload.get("conversationId")
        message_id = payload.get("messageId")
        actor = payload.get("actorUserId")
        emoji = payload.get("emoji")
        correlation_id = payload.get("correlationId")
        if (
            isinstance(conversation_id, str)
            and isinstance(message_id, str)
            and isinstance(actor, str)
            and (emoji is None or isinstance(emoji, str))
        ):
            await self.deliver(
                conversation_id,
                message_id,
                actor,
                emoji,
                correlation_id if isinstance(correlation_id, str) else None,
            )

    async def deliver(
        self,
        conversation_id: str,
        message_id: str,
        actor_user_id: str,
        emoji: str | None,
        correlation_id: str | None,
    ) -> None:
        await self._registry.close_expired(self._clock())
        online = self._registry.user_ids_with_open_connections(self._clock())
        if not online:
            return

        loaded = await asyncio.to_thread(self._load, conversation_id, message_id, online)
        if loaded is None:
            return
        recipients, counts = loaded
        if not recipients:
            return

        event = self._build_event(
            conversation_id, message_id, order_counts(counts), actor_user_id, emoji
        )
        connections = self._registry.open_connections_for(sorted(recipients), self._clock())
        result = await self._registry.deliver([(connection, event) for connection in connections])
        self._log.fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(connections),
            failures=result.failed,
            notice_type=NOTICE_REACTIONS,
        )

    def _load(
        self, conversation_id: str, message_id: str, online: set[str]
    ) -> tuple[set[str], list[ReactionCount]] | None:
        with self._unit_of_work() as repos:
            message = repos.messages.get(message_id)
            if (
                message is None
                or message.conversation_id != conversation_id
                or message.is_deleted
            ):
                return None
            recipients = repos.realtime.current_participants_joined_by(
                conversation_id, sorted(online), message.created_at
            )
            counts = (
                repos.reactions.counts_for([message.id]).get(message.id, [])
                if recipients
                else []
            )
        return recipients, counts
