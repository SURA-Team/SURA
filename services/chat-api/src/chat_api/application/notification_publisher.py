"""Avisos do Chat publicados no Serviço de Notificações (SPEC-028, pesquisa R4 e R5;
decisões D4 a D8).

Na transação de `sendMessage` (`MessageNotifications.stage`), a regra de
`domain/notification_rules.py` decide quem recebe e com que tipo, e os `NotificationEvent`
prontos são gravados em `notification_outbox`. Se a transação for desfeita, o pedido
também é. Depois do commit, fora da resposta ao autor, `publish_now` tenta publicar na
hora; o que não foi aceito é repetido pela rotina `chat_api.jobs.publish_notifications`
(`NotificationOutboxDispatcher.run_pass`). A falha da publicação nunca desfaz a mensagem.

O padrão é o da SPEC-040 no `files-api` e no `users-api` (D3 de lá):

- aceito (`accepted` ou `duplicate`): o pedido é apagado;
- recusado com 400 ou 403 de um evento só: erro de programação; o pedido fica, com o
  código do erro, e repete uma vez por hora;
- demais falhas: repete com espera de 5 segundos a 5 minutos;
- o pedido com mais de 30 dias é apagado sem publicar.

O Serviço de Notificações não envia push de fato com mais de 15 minutos de atraso; o
contador cobre quem abre o aplicativo (R4).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from sura_common.notifications import (
    EventPublishResult,
    NotificationEvent,
    NotificationRecipient,
    PublishOutcome,
)

from chat_api.application.ports.directory import StructureRef
from chat_api.application.ports.notifications import (
    NotificationOutbox,
    NotificationOutboxLog,
    NotificationPublishing,
    OutboxEntry,
)
from chat_api.application.ports.repositories import Repositories
from chat_api.domain.conversation import ChannelKind, Conversation
from chat_api.domain.conversation_request import RequestEffect
from chat_api.domain.message import Message
from chat_api.domain.notification_rules import (
    MessageFacts,
    PlannedNotification,
    conversation_name,
    plan_notifications,
)

# Reserva de quem está publicando.
CLAIM_LEASE = timedelta(seconds=60)
# Espera entre tentativas: 5 s, 10 s, 20 s... até 5 minutos.
RETRY_BASE_DELAY = timedelta(seconds=5)
RETRY_MAX_DELAY = timedelta(minutes=5)
# Recusado com 400 ou 403: repete devagar, à espera de uma correção.
REJECTED_RETRY_DELAY = timedelta(hours=1)
# Guarda do pedido (modelo de dados).
OUTBOX_RETENTION = timedelta(days=30)
# Até 100 eventos por chamada, o limite do contrato.
DEFAULT_BATCH_SIZE = 100
DEFAULT_MAX_BATCHES = 10


def utc_now() -> datetime:
    return datetime.now(UTC)


def retry_delay(attempts: int) -> timedelta:
    """Espera antes da tentativa seguinte, depois de `attempts` tentativas com falha."""

    exponent = max(attempts - 1, 0)
    return min(RETRY_BASE_DELAY * (2 ** min(exponent, 16)), RETRY_MAX_DELAY)


@dataclass(frozen=True, slots=True)
class OutboxFailure:
    """Pedido que não foi aceito: só a chave, o tipo e o código do erro."""

    event_key: str
    event_type: str
    attempts: int
    error_code: str | None
    status_code: int | None
    next_attempt_at: datetime


@dataclass
class OutboxPassReport:
    """O que uma passagem ou uma publicação imediata fez."""

    published: list[str] = field(default_factory=list)
    rejected: list[OutboxFailure] = field(default_factory=list)
    retried: list[OutboxFailure] = field(default_factory=list)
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
    ) -> None:
        self._outbox = outbox
        self._publisher = publisher
        self._clock = clock
        self._batch_size = batch_size
        self._max_batches = max_batches

    def run_pass(self, correlation_id: str | None = None) -> OutboxPassReport:
        """Uma passagem da rotina: apaga os vencidos e publica os pendentes."""

        report = OutboxPassReport()
        now = self._clock()
        report.purged = self._outbox.purge_created_before(now - OUTBOX_RETENTION)
        for _ in range(self._max_batches):
            now = self._clock()
            entries = self._outbox.claim_due(now, now + CLAIM_LEASE, self._batch_size)
            if not entries:
                break
            self._publish(entries, report, correlation_id)
            if len(entries) < self._batch_size:
                break
        return report

    def publish_now(
        self, event_keys: Sequence[str], correlation_id: str | None = None
    ) -> OutboxPassReport:
        """Publica os pedidos com as chaves dadas; o já reservado ou publicado é ignorado."""

        report = OutboxPassReport()
        if not event_keys:
            return report
        now = self._clock()
        entries = self._outbox.claim_keys(list(event_keys), now, now + CLAIM_LEASE)
        if entries:
            self._publish(entries, report, correlation_id)
        return report

    def _publish(
        self,
        entries: list[OutboxEntry],
        report: OutboxPassReport,
        correlation_id: str | None,
    ) -> None:
        results = self._publisher.publish([entry.event for entry in entries], correlation_id)
        by_key: dict[str, EventPublishResult] = {r.event_key: r for r in results}
        delivered: list[str] = []
        now = self._clock()

        for entry in entries:
            result = by_key.get(entry.event.event_key)
            if result is not None and result.outcome.delivered:
                delivered.append(entry.entry_id)
                report.published.append(entry.event.event_key)
                continue
            attempts = entry.attempts + 1
            if result is not None and result.outcome is PublishOutcome.REJECTED:
                next_attempt_at = now + REJECTED_RETRY_DELAY
                target = report.rejected
            else:
                next_attempt_at = now + retry_delay(attempts)
                target = report.retried
            error_code = result.error_code if result is not None else "missing_result"
            self._outbox.reschedule(entry.entry_id, attempts, next_attempt_at, error_code)
            target.append(
                OutboxFailure(
                    event_key=entry.event.event_key,
                    event_type=entry.event.type,
                    attempts=attempts,
                    error_code=error_code,
                    status_code=result.status_code if result is not None else None,
                    next_attempt_at=next_attempt_at,
                )
            )
        if delivered:
            self._outbox.delete(delivered)


PropertyLookup = Callable[[Sequence[str], str | None], dict[str, StructureRef]]
"""`ProfileResolver.properties`: o nome da propriedade, do cache ou de Estrutura
Organizacional; sem resposta, vazio."""


class MessageNotifications:
    """Grava os avisos da mensagem na transação e os publica depois do commit."""

    def __init__(
        self,
        dispatcher: NotificationOutboxDispatcher,
        properties: PropertyLookup,
        log: NotificationOutboxLog,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._dispatcher = dispatcher
        self._properties = properties
        self._log = log
        self._clock = clock

    def conversation_name(
        self, conversation: Conversation, correlation_id: str | None
    ) -> str | None:
        """O nome da conversa no aviso, lido antes da transação (pesquisa R5)."""

        shape = conversation.shape
        property_name = None
        if shape.channel_kind is ChannelKind.PROPERTY and shape.property_id:
            ref = self._properties([shape.property_id], correlation_id).get(shape.property_id)
            property_name = ref.name if ref is not None else None
        return conversation_name(shape, property_name)

    def stage(
        self,
        repos: Repositories,
        *,
        conversation: Conversation,
        message: Message,
        request_effect: RequestEffect,
        conversation_name: str | None,
        mentioned_user_ids: Sequence[str] = (),
        mentions_everyone: bool = False,
        thread_audience_user_ids: Sequence[str] | None = None,
    ) -> tuple[str, ...]:
        """Grava os avisos da mensagem nova na transação aberta; devolve as chaves.

        Quem recebe sai das participações vigentes, com as não lidas e o silêncio de
        agora, lidos depois da gravação da mensagem e do avanço da marca do autor.
        As menções (SPEC-030, T041) já vêm conferidas contra os participantes vigentes:
        a menção fura o silêncio (DEC-006 q3). Na resposta em thread, só a plateia dela
        recebe (SPEC-030, N7); `None` é mensagem fora da thread.
        """

        facts = MessageFacts(
            message_id=message.id,
            conversation_id=conversation.id,
            conversation_type=conversation.shape.type,
            conversation_name=conversation_name,
            author_id=message.author_user_id,
            occurred_at=message.created_at,
            request_effect=request_effect,
            mentioned_user_ids=frozenset(mentioned_user_ids),
            mentions_everyone=mentions_everyone,
            thread_audience_user_ids=(
                frozenset(thread_audience_user_ids)
                if thread_audience_user_ids is not None
                else None
            ),
        )
        planned = plan_notifications(facts, repos.mutes.notification_recipients(conversation.id))
        now = self._clock()
        for item in planned:
            repos.notification_outbox.stage(to_event(item), now)
        return tuple(item.event_key for item in planned)

    def publish_now(self, event_keys: Sequence[str], correlation_id: str | None) -> None:
        """Publica logo depois do commit. Nunca levanta: o que falhar fica para a rotina."""

        if not event_keys:
            return
        try:
            report = self._dispatcher.publish_now(event_keys, correlation_id)
        except Exception as exc:  # noqa: BLE001 - o pedido continua gravado para a rotina
            self._log.immediate_failed(type(exc).__name__, correlation_id)
            return
        self._log.report(report, summary=False)


def to_event(item: PlannedNotification) -> NotificationEvent:
    """O `NotificationEvent` do contrato de Notificações."""

    return NotificationEvent(
        event_key=item.event_key,
        type=item.type.value,
        occurred_at=item.occurred_at,
        recipients=tuple(
            NotificationRecipient(user_id, pending) for user_id, pending in item.recipients
        ),
        item_id=item.item_id,
        actor_id=item.actor_id,
        group_key=item.group_key,
        params=dict(item.params),
    )
