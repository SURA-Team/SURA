"""Publicacao dos pedidos de envio de avisos (SPEC-037, D3), como no files-api.

O pedido e gravado em `notification_outbox` na transacao do fato. Depois do commit, quem
gravou tenta publicar na hora (`publish_now`); o que nao foi aceito e repetido pela rotina
`tasks_api.jobs.publish_notifications` (`run_pass`), a cada 30 segundos, ate o 202.

- Aceito (`accepted` ou `duplicate`): o pedido e apagado.
- Recusado com 400 ou 403 de um evento so: erro de programacao. O pedido fica, com o
  codigo do erro, e passa a repetir uma vez por hora: uma correcao na versao seguinte
  ainda o entrega.
- Demais falhas: repete com espera de 5 segundos a 5 minutos.
- O pedido com mais de 30 dias e apagado, porque o aviso ja nao entraria na central.
- O aviso de prazo que deixou de valer enquanto esperava (tarefa concluida, devolvida ou com
  outro prazo, ou horario passado ha mais de 2 horas) e apagado sem publicar (FR-002, FR-003).

A reserva leva `next_attempt_at` para daqui a 60 segundos: duas passagens ao mesmo tempo
nao publicam o mesmo pedido, e o pedido de um processo que caiu volta sozinho.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sura_common.notifications import EventPublishResult, PublishOutcome

from tasks_api.application.ports.notification_outbox import (
    NotificationOutbox,
    NotificationPublishing,
    OutboxEntry,
    StaleNotices,
)

# Reserva de quem esta publicando.
CLAIM_LEASE = timedelta(seconds=60)
# Espera entre tentativas: 5 s, 10 s, 20 s... ate 5 minutos (D3).
RETRY_BASE_DELAY = timedelta(seconds=5)
RETRY_MAX_DELAY = timedelta(minutes=5)
# Pedido recusado com 400 ou 403: repete devagar, a espera de uma correcao.
REJECTED_RETRY_DELAY = timedelta(hours=1)
# Guarda do pedido: depois disso, o aviso ja nao entraria na central (D3).
OUTBOX_RETENTION = timedelta(days=30)
# Ate 100 eventos por chamada, o limite do contrato.
DEFAULT_BATCH_SIZE = 100
DEFAULT_MAX_BATCHES = 10


def utc_now() -> datetime:
    return datetime.now(UTC)


def retry_delay(attempts: int) -> timedelta:
    """Espera antes da tentativa seguinte, depois de `attempts` tentativas com falha."""

    exponent = max(attempts - 1, 0)
    # Limita o expoente antes de multiplicar: depois de 7 tentativas ja passou do teto.
    delay = RETRY_BASE_DELAY * (2 ** min(exponent, 16))
    return min(delay, RETRY_MAX_DELAY)


@dataclass(frozen=True, slots=True)
class OutboxFailure:
    """Pedido que nao foi aceito. So a chave e o codigo do erro, nunca o conteudo."""

    event_key: str
    event_type: str
    attempts: int
    error_code: str | None
    status_code: int | None
    next_attempt_at: datetime


@dataclass
class OutboxPassReport:
    """O que uma passagem ou uma publicacao imediata fez."""

    published: list[str] = field(default_factory=list)
    rejected: list[OutboxFailure] = field(default_factory=list)
    retried: list[OutboxFailure] = field(default_factory=list)
    # Avisos de prazo apagados sem publicar, porque deixaram de valer.
    discarded: list[str] = field(default_factory=list)
    purged: int = 0


class NotificationOutboxDispatcher:
    """Reserva, publica e conclui os pedidos de envio."""

    def __init__(
        self,
        outbox: NotificationOutbox,
        publisher: NotificationPublishing,
        clock: Callable[[], datetime] = utc_now,
        batch_size: int = DEFAULT_BATCH_SIZE,
        max_batches: int = DEFAULT_MAX_BATCHES,
        stale_notices: StaleNotices | None = None,
    ) -> None:
        self._stale_notices = stale_notices
        self._outbox = outbox
        self._publisher = publisher
        self._clock = clock
        self._batch_size = batch_size
        self._max_batches = max_batches

    def run_pass(self, correlation_id: str | None = None) -> OutboxPassReport:
        """Uma passagem da rotina: apaga os vencidos e publica os pedidos pendentes."""

        report = OutboxPassReport()
        now = self._clock()
        report.purged = self._outbox.purge_created_before(now - OUTBOX_RETENTION)

        for _ in range(self._max_batches):
            now = self._clock()
            entries = self._outbox.claim_due(now, now + CLAIM_LEASE, self._batch_size)
            if not entries:
                break
            self._publish(self._drop_stale(entries, report, now), report, correlation_id)
            if len(entries) < self._batch_size:
                break
        return report

    def publish_now(
        self, event_keys: Sequence[str], correlation_id: str | None = None
    ) -> OutboxPassReport:
        """Publica logo depois do commit os pedidos com as chaves dadas.

        O pedido ja reservado por outra passagem, ou ja publicado, e ignorado. O que falhar
        fica para a rotina.
        """

        report = OutboxPassReport()
        if not event_keys:
            return report
        now = self._clock()
        entries = self._outbox.claim_keys(list(event_keys), now, now + CLAIM_LEASE)
        self._publish(self._drop_stale(entries, report, now), report, correlation_id)
        return report

    def _drop_stale(
        self, entries: list[OutboxEntry], report: OutboxPassReport, now: datetime
    ) -> list[OutboxEntry]:
        """Apaga os avisos que deixaram de valer e devolve os que ainda saem."""

        if self._stale_notices is None or not entries:
            return entries
        stale = set(self._stale_notices.keys_of(entries, now))
        if not stale:
            return entries
        self._outbox.delete(sorted(stale))
        report.discarded.extend(sorted(stale))
        return [entry for entry in entries if entry.event_key not in stale]

    def _publish(
        self,
        entries: list[OutboxEntry],
        report: OutboxPassReport,
        correlation_id: str | None,
    ) -> None:
        if not entries:
            return
        results = self._publisher.publish([entry.event for entry in entries], correlation_id)
        by_key: dict[str, EventPublishResult] = {result.event_key: result for result in results}
        delivered: list[str] = []
        now = self._clock()

        for entry in entries:
            result = by_key.get(entry.event_key)
            if result is not None and result.outcome.delivered:
                delivered.append(entry.event_key)
                report.published.append(entry.event_key)
                continue

            attempts = entry.attempts + 1
            if result is not None and result.outcome is PublishOutcome.REJECTED:
                next_attempt_at = now + REJECTED_RETRY_DELAY
                target = report.rejected
            else:
                next_attempt_at = now + retry_delay(attempts)
                target = report.retried
            error_code = result.error_code if result is not None else "missing_result"
            self._outbox.reschedule(entry.event_key, attempts, next_attempt_at, error_code)
            target.append(
                OutboxFailure(
                    event_key=entry.event_key,
                    event_type=entry.event.type,
                    attempts=attempts,
                    error_code=error_code,
                    status_code=result.status_code if result is not None else None,
                    next_attempt_at=next_attempt_at,
                )
            )

        if delivered:
            self._outbox.delete(delivered)
