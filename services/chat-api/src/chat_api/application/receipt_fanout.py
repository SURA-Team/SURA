"""Distribuicao do recibo de entrega e leitura as conexoes desta instancia (SPEC-025, T030;
pesquisa R7; data-model, "Aviso entre instancias").

A escuta do `chat_realtime` entrega o aviso `receipts` pela entrada do despacho de
`MessageFanout.on_notice`. Aqui:

- sem conexao local aberta, nada e lido no banco;
- le, no intervalo de `seq` do aviso, os recibos de `recipientId` nas mensagens cujos
  autores tem conexao aberta nesta instancia e continuam na conversa, e o status resumido
  de cada uma (DEC-053 q1). Nunca no canal (FR-004);
- entrega `receipt.updated` so as conexoes de cada autor (FR-007), com ate 100 mensagens
  por evento; mais que isso vira varios eventos (decisao D6). No grupo, cada item leva
  tambem `readCount` e `recipientsCount` (DEC-085 q1);
- registra o log `chat_realtime_receipts_fanout`, so com quantidades.

O aviso entra na fila da conversa, depois do `message` que o precedeu (decisao D15 do
plano): os recibos de uma conversa chegam ao autor em ordem. A entrega e melhor esforco: o
recibo perdido volta na proxima `listConversationMessages` (pesquisa R9).
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from chat_api.application.member_sync_service import utc_now
from chat_api.application.ports.realtime import ConnectionRegistry, RealtimeConnection
from chat_api.application.ports.repositories import UnitOfWork
from chat_api.domain.receipts import (
    DeliveryStatus,
    conversation_has_receipts,
    summary_from_counts,
)

NOTICE_RECEIPTS = "receipts"
# Mensagens por evento `receipt.updated` (Contrato WebSocket do Chat, `maxItems`).
MAX_ITEMS_PER_EVENT = 100


@dataclass(frozen=True, slots=True)
class ReceiptItem:
    """Um item de `receipt.updated`: o recibo de `recipientId` e o resumo novo."""

    message_id: str
    seq: int
    delivery_status: DeliveryStatus
    delivered_at: datetime
    read_at: datetime | None
    # "Lida por X de Y", so no grupo (DEC-085 q1, T051).
    read_count: int | None = None
    recipients_count: int | None = None


# Monta o evento `receipt.updated` a partir da conversa, do destinatario e dos itens.
ReceiptEventBuilder = Callable[[str, str, list[ReceiptItem]], dict[str, Any]]


class ReceiptFanoutLogPort(Protocol):
    def receipts_fanout(
        self,
        *,
        correlation_id: str | None,
        conversation_id: str,
        connections: int,
        failures: int,
    ) -> None: ...


class ReceiptFanout:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        registry: ConnectionRegistry,
        build_event: ReceiptEventBuilder,
        log: ReceiptFanoutLogPort,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._registry = registry
        self._build_event = build_event
        self._log = log
        self._clock = clock

    async def on_notice(self, payload: dict[str, Any]) -> None:
        """Trata o aviso `receipts`; sem os campos esperados, e ignorado."""

        conversation_id = payload.get("conversationId")
        recipient_id = payload.get("recipientId")
        from_seq = payload.get("fromSeq")
        to_seq = payload.get("toSeq")
        correlation_id = payload.get("correlationId")
        if (
            isinstance(conversation_id, str)
            and isinstance(recipient_id, str)
            and _is_seq(from_seq)
            and _is_seq(to_seq)
        ):
            await self.deliver(
                conversation_id,
                recipient_id,
                from_seq,
                to_seq,
                correlation_id if isinstance(correlation_id, str) else None,
            )

    async def deliver(
        self,
        conversation_id: str,
        recipient_id: str,
        from_seq: int,
        to_seq: int,
        correlation_id: str | None,
    ) -> None:
        await self._registry.close_expired(self._clock())
        online = self._registry.user_ids_with_open_connections(self._clock())
        online.discard(recipient_id)
        if not online:
            return

        by_author = await asyncio.to_thread(
            self._load, conversation_id, recipient_id, from_seq, to_seq, online
        )
        if not by_author:
            return

        deliveries: list[tuple[RealtimeConnection, dict[str, Any]]] = []
        for author_id, items in by_author.items():
            connections = self._registry.open_connections_for([author_id], self._clock())
            if not connections:
                continue
            for start in range(0, len(items), MAX_ITEMS_PER_EVENT):
                event = self._build_event(
                    conversation_id, recipient_id, items[start : start + MAX_ITEMS_PER_EVENT]
                )
                deliveries.extend((connection, event) for connection in connections)
        if not deliveries:
            return
        result = await self._registry.deliver(deliveries)
        self._log.receipts_fanout(
            correlation_id=correlation_id,
            conversation_id=conversation_id,
            connections=len(deliveries),
            failures=result.failed,
        )

    def _load(
        self,
        conversation_id: str,
        recipient_id: str,
        from_seq: int,
        to_seq: int,
        online: set[str],
    ) -> dict[str, list[ReceiptItem]]:
        with self._unit_of_work() as repos:
            conversation = repos.conversations.get(conversation_id)
            if conversation is None or not conversation_has_receipts(conversation.shape.type):
                return {}
            # So o autor que continua na conversa ve o recibo (FR-007).
            authors = repos.realtime.current_participants_among(
                conversation_id, sorted(online)
            )
            if not authors:
                return {}
            receipts = repos.receipts.recipient_receipts(
                conversation_id, recipient_id, from_seq, to_seq, sorted(authors)
            )
            if not receipts:
                return {}
            counts = repos.receipts.counts_for_messages(
                conversation_id, [r.message_id for r in receipts]
            )
            conversation_type = conversation.shape.type
        by_author: dict[str, list[ReceiptItem]] = {}
        for receipt in receipts:
            item = counts.get(receipt.message_id)
            summary = summary_from_counts(
                conversation_type,
                counting=item.counting if item is not None else 0,
                delivered=item.delivered if item is not None else 0,
                read=item.read if item is not None else 0,
            )
            by_author.setdefault(receipt.author_user_id, []).append(
                ReceiptItem(
                    message_id=receipt.message_id,
                    seq=receipt.seq,
                    delivery_status=summary.status,
                    delivered_at=receipt.delivered_at,
                    read_at=receipt.read_at,
                    read_count=summary.read_count,
                    recipients_count=summary.recipients_count,
                )
            )
        return by_author


def _is_seq(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0
