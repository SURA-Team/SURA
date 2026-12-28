"""Rotina de guarda dos avisos (SPEC-040, T109; D15 e FR-019).

Uma passagem apaga, em lotes e cada lote na sua transacao:

1. os avisos da central com `occurred_at` de mais de `retention_days` dias;
2. os eventos com `occurred_at` de mais de `retention_days` dias, processados ou ainda
   pendentes, que nao tem mais aviso na central (a chave serve a idempotencia ate la);
3. os registros de aparelho vencidos (`expires_at` ate agora; D9).

A leitura da central ja deixa de fora o aviso vencido, mesmo que a rotina atrase: a rotina
so libera o espaco. Nenhum evento de auditoria e gerado (D15).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from notifications_api.application.ports.repositories import Repositories, UnitOfWork

DEFAULT_BATCH_SIZE = 1000


@dataclass(frozen=True, slots=True)
class PurgeReport:
    """Resumo da passagem, so com contagens e o corte."""

    cutoff: datetime
    retention_days: int
    notifications_deleted: int = 0
    events_deleted: int = 0
    devices_deleted: int = 0
    duration_seconds: float = 0.0

    def as_log_fields(self) -> dict[str, object]:
        return {
            "cutoff": self.cutoff.isoformat(),
            "retentionDays": self.retention_days,
            "notificationsDeleted": self.notifications_deleted,
            "eventsDeleted": self.events_deleted,
            "devicesDeleted": self.devices_deleted,
            "durationMs": round(self.duration_seconds * 1000),
        }


class PurgeExpired:
    """Apaga o que passou da guarda, em lotes de `batch_size`."""

    def __init__(
        self,
        *,
        unit_of_work: UnitOfWork,
        clock: Callable[[], datetime],
        retention_days: int,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        if retention_days <= 0 or batch_size <= 0:
            raise ValueError("Prazo de guarda e lote devem ser positivos.")
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._retention_days = retention_days
        self._batch_size = batch_size

    def run(self) -> PurgeReport:
        started = time.monotonic()
        now = self._clock()
        cutoff = now - timedelta(days=self._retention_days)

        # Os avisos antes dos eventos, pela chave estrangeira.
        size = self._batch_size
        notifications = self._drain(lambda r: r.notifications.delete_older_than(cutoff, size))
        events = self._drain(lambda r: r.events.delete_older_than(cutoff, size))
        devices = self._drain(lambda r: r.devices.delete_expired(now, size))

        return PurgeReport(
            cutoff=cutoff,
            retention_days=self._retention_days,
            notifications_deleted=notifications,
            events_deleted=events,
            devices_deleted=devices,
            duration_seconds=time.monotonic() - started,
        )

    def _drain(self, delete_batch: Callable[[Repositories], int]) -> int:
        total = 0
        while True:
            with self._unit_of_work() as repositories:
                deleted = delete_batch(repositories)
            total += deleted
            if deleted < self._batch_size:
                return total
