"""Portas do pedido de envio de avisos ao Servico de Notificacoes (SPEC-040, D3).

O pedido e gravado em `notification_outbox`, na transacao do fato, e repetido ate o 202.
A gravacao acontece dentro da transacao de quem cria o fato (infraestrutura); estas
portas cobrem so a reserva, a publicacao e a limpeza, usadas pela rotina e pela
publicacao imediata depois do commit.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sura_common.notifications import EventPublishResult, NotificationEvent

from files_api.domain.file import FileRecord

TransitionNotifications = Callable[
    [FileRecord, FileRecord, Callable[[], bool]], list[NotificationEvent]
]
"""Monta, na transacao de `transition`, os eventos da mudanca de um registro para outro.

Recebe o registro antes e depois da mudanca e a consulta do vinculo da foto de perfil,
feita com a linha bloqueada (`files_api.application.file_notifications`)."""


@dataclass(frozen=True, slots=True)
class OutboxEntry:
    """Pedido de envio reservado para publicacao."""

    entry_id: str
    event: NotificationEvent
    attempts: int
    created_at: datetime


class NotificationOutbox(Protocol):
    """Tabela `notification_outbox` do banco do servico."""

    def claim_due(
        self, now: datetime, lease_until: datetime, limit: int
    ) -> list[OutboxEntry]:
        """Reserva ate `limit` pedidos vencidos, mais antigos primeiro.

        A reserva leva `next_attempt_at` a `lease_until`, com as linhas bloqueadas sem
        esperar quem ja as bloqueou (`FOR UPDATE SKIP LOCKED`): duas passagens ao mesmo
        tempo nunca pegam o mesmo pedido.
        """
        ...

    def claim_keys(
        self, event_keys: Sequence[str], now: datetime, lease_until: datetime
    ) -> list[OutboxEntry]:
        """Reserva, como `claim_due`, so os pedidos vencidos com as chaves dadas."""
        ...

    def delete(self, entry_ids: Sequence[str]) -> None:
        """Apaga os pedidos aceitos pelo Servico de Notificacoes."""
        ...

    def reschedule(
        self,
        entry_id: str,
        attempts: int,
        next_attempt_at: datetime,
        last_error: str | None,
    ) -> None:
        """Guarda a tentativa que falhou e quando repetir."""
        ...

    def purge_created_before(self, cutoff: datetime) -> int:
        """Apaga os pedidos criados antes do instante dado e devolve quantos."""
        ...


class NotificationPublishing(Protocol):
    """Publicacao em `publishNotifications` (`sura_common.notifications`)."""

    def publish(
        self, events: Sequence[NotificationEvent], correlation_id: str | None = None
    ) -> list[EventPublishResult]: ...


class ImmediateNotificationPublishing(Protocol):
    """Publicacao logo depois da mudanca confirmada, sem esperar a rotina (SC-002).

    Nunca levanta: o que falhar fica no pedido de envio, para a rotina.
    """

    def publish_now(self, event_keys: Sequence[str]) -> None: ...
