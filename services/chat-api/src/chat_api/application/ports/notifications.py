"""Portas do pedido de envio dos avisos do Chat (SPEC-028, pesquisa R4; decisão D4).

O pedido é gravado em `notification_outbox` na transação da mensagem
(`NotificationOutboxWriter`, dentro do `UnitOfWork`), publicado logo depois do commit e
repetido pela rotina `publish_notifications` (`NotificationOutbox`, com transações
próprias). É o desenho da SPEC-040 no `files-api` e no `users-api`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sura_common.notifications import EventPublishResult, NotificationEvent


@dataclass(frozen=True, slots=True)
class OutboxEntry:
    """Pedido de envio reservado para publicação."""

    entry_id: str
    event: NotificationEvent
    attempts: int
    created_at: datetime


class NotificationOutboxWriter(Protocol):
    """Gravação do pedido na transação aberta pelo `UnitOfWork`."""

    def stage(self, event: NotificationEvent, now: datetime) -> None:
        """Grava o pedido; a mesma `eventKey` não grava outro."""
        ...


class NotificationOutbox(Protocol):
    """Reserva, conclusão e limpeza dos pedidos, cada uma numa transação curta."""

    def claim_due(
        self, now: datetime, lease_until: datetime, limit: int
    ) -> list[OutboxEntry]:
        """Reserva até `limit` pedidos vencidos (`FOR UPDATE SKIP LOCKED`), levando
        `next_attempt_at` a `lease_until`."""
        ...

    def claim_keys(
        self, event_keys: Sequence[str], now: datetime, lease_until: datetime
    ) -> list[OutboxEntry]:
        """Como `claim_due`, só com as chaves dadas."""
        ...

    def delete(self, entry_ids: Sequence[str]) -> None: ...

    def reschedule(
        self,
        entry_id: str,
        attempts: int,
        next_attempt_at: datetime,
        last_error: str | None,
    ) -> None: ...

    def purge_created_before(self, cutoff: datetime) -> int: ...


class NotificationPublishing(Protocol):
    """`publishNotifications` pelo cliente `sura_common.notifications`."""

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]: ...


class NotificationOutboxLog(Protocol):
    """Log do pedido de envio: só chaves, tipos, tentativas e códigos de erro."""

    def report(self, report: object, *, summary: bool) -> None: ...

    def immediate_failed(self, error_type: str, correlation_id: str | None) -> None: ...
