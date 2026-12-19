"""Portas do pedido de envio de avisos ao Servico de Notificacoes (SPEC-037, D3).

O pedido e gravado em `notification_outbox`, na transacao do fato
(`NotificationOutboxWriter`, um dos repositorios da unidade de trabalho), e repetido ate o
202. As demais portas cobrem a reserva, a publicacao e a limpeza, usadas pela rotina
`publish_notifications` e pela publicacao imediata depois do commit. Mesmo desenho do
files-api (SPEC-040, D3).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sura_common.notifications import EventPublishResult, NotificationEvent


@dataclass(frozen=True, slots=True)
class OutboxEntry:
    """Pedido de envio reservado para publicacao."""

    event: NotificationEvent
    attempts: int
    created_at: datetime

    @property
    def event_key(self) -> str:
        return self.event.event_key


class NotificationOutboxWriter(Protocol):
    """Gravacao do pedido na transacao aberta da unidade de trabalho."""

    def stage(self, event: NotificationEvent, now: datetime) -> None:
        """Grava o pedido; a mesma `eventKey` repetida nao grava outro."""
        ...


class NotificationOutbox(Protocol):
    """Tabela `notification_outbox`, para a rotina e a publicacao imediata."""

    def claim_due(self, now: datetime, lease_until: datetime, limit: int) -> list[OutboxEntry]:
        """Reserva ate `limit` pedidos vencidos, mais antigos primeiro.

        A reserva leva `next_attempt_at` a `lease_until`, com as linhas bloqueadas sem
        esperar quem ja as bloqueou (`FOR UPDATE SKIP LOCKED`).
        """
        ...

    def claim_keys(
        self, event_keys: Sequence[str], now: datetime, lease_until: datetime
    ) -> list[OutboxEntry]:
        """Reserva, como `claim_due`, so os pedidos vencidos com as chaves dadas."""
        ...

    def delete(self, event_keys: Sequence[str]) -> None:
        """Apaga os pedidos aceitos pelo Servico de Notificacoes."""
        ...

    def reschedule(
        self,
        event_key: str,
        attempts: int,
        next_attempt_at: datetime,
        last_error: str | None,
    ) -> None:
        """Guarda a tentativa que falhou e quando repetir."""
        ...

    def purge_created_before(self, cutoff: datetime) -> int:
        """Apaga os pedidos criados antes do instante dado e devolve quantos."""
        ...


class StaleNotices(Protocol):
    """Pedidos que perderam o sentido enquanto esperavam o envio."""

    def keys_of(self, entries: Sequence[OutboxEntry], now: datetime) -> list[str]:
        """As chaves que nao devem mais sair, entre os pedidos reservados."""
        ...


class NotificationPublishing(Protocol):
    """Publicacao em `publishNotifications` (`sura_common.notifications`)."""

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]: ...


class ImmediateNotificationPublishing(Protocol):
    """Publicacao logo depois da alteracao confirmada, sem esperar a rotina (SC-002).

    Nunca levanta: o que falhar fica no pedido de envio, para a rotina. Numa requisicao, sai
    depois da resposta, para quem agiu nao esperar o Servico de Notificacoes.
    """

    def publish_now(self, event_keys: Sequence[str], correlation_id: str | None) -> None: ...
