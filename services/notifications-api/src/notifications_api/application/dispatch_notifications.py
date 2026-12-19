"""Despacho dos eventos publicados (SPEC-040, T044; D4, D5 e D7).

Por lote de eventos:

1. reserva os eventos com `FOR UPDATE SKIP LOCKED` e uma reserva de 60 segundos, para
   dois processos nao pegarem o mesmo;
2. consulta `lookupUserDirectory` para a situacao dos destinatarios e o nome de quem fez
   a acao; com Usuarios fora, os eventos voltam para a espera (5 s a 5 min), sem desistir;
3. descarta o destinatario inexistente ou `inactive` (FR-005) e o proprio autor (FR-006),
   e apaga os aparelhos do inativado;
4. na mesma transacao, grava os avisos da central, apaga os dados do evento e o conclui;
5. depois do commit, monta um push por destinatario e grupo e o envia.

O push sai no maximo uma vez por evento: se o processo cair entre o passo 4 e o 5, o
push se perde, e o aviso esta na central. O evento processado mais de 15 minutos depois
de `occurredAt` vai so para a central. A falha do push nunca desfaz o aviso.

Os logs levam so identificadores, contagens e o resumo do token: nunca o nome, o e-mail,
o titulo, o texto nem o token completo (D15).
"""

from __future__ import annotations

import json
import logging
import uuid
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from sura_common.logging import build_log_record

from notifications_api.application.errors import DependencyUnavailableError
from notifications_api.application.ports.push_sender import PushSender
from notifications_api.application.ports.repositories import (
    NewNotification,
    PendingEvent,
    UnitOfWork,
)
from notifications_api.application.ports.user_directory import (
    DirectoryEntry,
    UserDirectory,
)
from notifications_api.domain.catalog import (
    Catalog,
    CatalogEntry,
    UnknownTypeError,
    grouped_target,
)
from notifications_api.domain.notification import card_key_for, group_key_for
from notifications_api.domain.push import (
    GroupState,
    PushDevice,
    PushOutcome,
    build_push_message,
)

SERVICE_NAME = "notifications-api"
LOGGER_NAME = "notifications_api.dispatch"
# Limite de lotes por passagem: os eventos devolvidos voltam com espera, e a passagem
# termina antes disso; o limite so protege contra um laco por erro de programacao.
MAX_BATCHES_PER_PASS = 200


@dataclass(frozen=True, slots=True)
class DispatchPolicy:
    """Prazos do despacho (D4, D9 e D15), lidos das variaveis de ambiente."""

    lease_seconds: int = 60
    retry_min_seconds: int = 5
    retry_max_seconds: int = 300
    batch_size: int = 50
    push_cutoff_seconds: int = 900
    retention_days: int = 30

    def retry_delay(self, attempts: int) -> timedelta:
        """Espera da proxima tentativa: dobra a cada tentativa, de 5 s ate 5 min."""

        exponent = max(attempts - 1, 0)
        seconds = min(self.retry_min_seconds * (2 ** min(exponent, 16)), self.retry_max_seconds)
        return timedelta(seconds=seconds)


@dataclass
class DispatchReport:
    """Resumo de uma passagem, so com contagens (vai ao log em JSON)."""

    processed_events: int = 0
    released_events: int = 0
    notifications_created: int = 0
    discarded_recipients: int = 0
    removed_devices: int = 0
    pushes_sent: int = 0
    pushes_failed: int = 0
    pushes_skipped_late: int = 0
    rejected_tokens: int = 0
    users_unavailable: bool = False

    def as_log_fields(self) -> dict[str, Any]:
        return {
            "processedEvents": self.processed_events,
            "releasedEvents": self.released_events,
            "notificationsCreated": self.notifications_created,
            "discardedRecipients": self.discarded_recipients,
            "removedDevices": self.removed_devices,
            "pushesSent": self.pushes_sent,
            "pushesFailed": self.pushes_failed,
            "pushesSkippedLate": self.pushes_skipped_late,
            "rejectedTokens": self.rejected_tokens,
            "usersUnavailable": self.users_unavailable,
        }


@dataclass
class _PlannedGroup:
    """Um push a montar: destinatario, grupo e o aviso mais recente dele no lote."""

    recipient_id: str
    entry: CatalogEntry
    group_key: str
    item_id: str
    params: Mapping[str, str]
    actor_name: str | None
    notification_ids: list[uuid.UUID] = field(default_factory=list)
    events: int = 0
    pending_count: int | None = None


@dataclass(frozen=True, slots=True)
class _Recipient:
    user_id: str
    pending_count: int | None


class DispatchNotifications:
    def __init__(
        self,
        *,
        unit_of_work: UnitOfWork,
        directory: UserDirectory,
        sender: PushSender,
        catalog: Catalog,
        clock: Callable[[], datetime],
        policy: DispatchPolicy,
        env: str = "local",
        logger: logging.Logger | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._directory = directory
        self._sender = sender
        self._catalog = catalog
        self._clock = clock
        self._policy = policy
        self._env = env
        self._logger = logger or logging.getLogger(LOGGER_NAME)

    def run_pass(
        self,
        correlation_id: str | None = None,
        event_ids: Sequence[uuid.UUID] | None = None,
    ) -> DispatchReport:
        """Processa os eventos pendentes; com `event_ids`, so esses (despacho imediato).

        Sem `event_ids`, repete os lotes ate nao sobrar evento reservavel agora.
        """

        report = DispatchReport()
        if event_ids is not None:
            if event_ids:
                self._run_batch(report, correlation_id, list(event_ids))
            return report

        for _ in range(MAX_BATCHES_PER_PASS):
            if not self._run_batch(report, correlation_id, None):
                break
        return report

    def _run_batch(
        self,
        report: DispatchReport,
        correlation_id: str | None,
        event_ids: list[uuid.UUID] | None,
    ) -> bool:
        now = self._clock()
        with self._unit_of_work() as repositories:
            events = repositories.events.reserve(
                now,
                now + timedelta(seconds=self._policy.lease_seconds),
                limit=len(event_ids) if event_ids else self._policy.batch_size,
                event_ids=event_ids,
            )
        if not events:
            return False

        known: list[tuple[PendingEvent, CatalogEntry]] = []
        for event in events:
            try:
                known.append((event, self._catalog.get(event.type)))
            except UnknownTypeError:
                # Tipo que saiu do catalogo: o evento espera a versao que o conhece, ate a
                # guarda de 30 dias.
                self._release(event, now, self._policy.retry_max_seconds)
                report.released_events += 1
                self._log(
                    "ERROR",
                    "Evento de tipo fora do catalogo",
                    eventType="notification_event_unknown_type",
                    eventId=str(event.id),
                )

        if not known:
            return True

        try:
            directory = self._lookup(known, correlation_id)
        except DependencyUnavailableError:
            report.users_unavailable = True
            for event, _ in known:
                self._release(event, now)
                report.released_events += 1
            self._log(
                "WARNING",
                "Despacho adiado: Servico de Usuarios indisponivel",
                eventType="notification_dispatch_deferred",
                correlationId=correlation_id,
                events=len(known),
            )
            return True

        planned: dict[tuple[str, str, str], _PlannedGroup] = {}
        for event, entry in known:
            try:
                self._process_event(event, entry, directory, now, report, planned)
            except Exception as exc:  # noqa: BLE001 - um evento com erro nao trava os outros
                self._release(event, now)
                report.released_events += 1
                self._log(
                    "ERROR",
                    "Falha ao processar o evento; ele volta para a espera",
                    eventType="notification_event_failed",
                    eventId=str(event.id),
                    errorType=type(exc).__name__,
                )

        self._send_pushes(planned.values(), now, report)
        return True

    def _lookup(
        self, events: Iterable[tuple[PendingEvent, CatalogEntry]], correlation_id: str | None
    ) -> dict[str, DirectoryEntry]:
        ids: list[str] = []
        for event, _ in events:
            ids.extend(recipient.user_id for recipient in _recipients(event.payload))
            actor_id = event.payload.get("actorId")
            if isinstance(actor_id, str):
                ids.append(actor_id)
        unique = list(dict.fromkeys(ids))
        if not unique:
            return {}
        return {entry.id: entry for entry in self._directory.lookup(unique, correlation_id)}

    def _process_event(
        self,
        event: PendingEvent,
        entry: CatalogEntry,
        directory: Mapping[str, DirectoryEntry],
        now: datetime,
        report: DispatchReport,
        planned: dict[tuple[str, str, str], _PlannedGroup],
    ) -> None:
        payload = event.payload
        params: dict[str, str] = dict(payload.get("params") or {})
        item_id = str(payload["itemId"])
        actor_id = payload.get("actorId")
        actor = directory.get(actor_id) if isinstance(actor_id, str) else None
        actor_name = actor.name if actor is not None else None
        group_key = group_key_for(event.type, item_id, payload.get("groupKey"))

        accepted: list[_Recipient] = []
        inactive: list[str] = []
        seen: set[str] = set()
        for recipient in _recipients(payload):
            if recipient.user_id in seen:
                continue
            seen.add(recipient.user_id)
            person = directory.get(recipient.user_id)
            if person is None or recipient.user_id == actor_id:
                report.discarded_recipients += 1
                continue
            if person.inactive:
                inactive.append(recipient.user_id)
                report.discarded_recipients += 1
                continue
            accepted.append(recipient)

        notifications: list[NewNotification] = []
        if entry.in_center and accepted:
            # SPEC-028: o titulo pode repetir o do push (`center_title`).
            title = entry.render_title(params, actor_name)
            summary = entry.render_summary(params, actor_name)
            target = entry.target(item_id, params)
            notifications = [
                NewNotification(
                    id=uuid.uuid4(),
                    event_id=event.id,
                    recipient_id=recipient.user_id,
                    module=entry.module,
                    type=entry.type,
                    item_id=item_id,
                    group_key=group_key,
                    title=title,
                    summary=summary,
                    actor_id=actor_id if isinstance(actor_id, str) else None,
                    actor_name=actor_name,
                    target_screen=target.screen,
                    target_params=dict(target.params),
                    occurred_at=event.occurred_at,
                    created_at=now,
                )
                for recipient in accepted
            ]

        with self._unit_of_work() as repositories:
            if inactive:
                report.removed_devices += repositories.devices.delete_for_users(inactive)
            inserted = set(repositories.notifications.add_many(notifications))
            completed = repositories.events.complete(event.id, now)
        report.processed_events += 1
        report.notifications_created += len(inserted)
        if not completed:
            return

        if now - event.occurred_at > timedelta(seconds=self._policy.push_cutoff_seconds):
            # Push muito atrasado confunde mais do que informa: so a central (D4).
            report.pushes_skipped_late += len(accepted)
            return

        by_recipient = {n.recipient_id: n.id for n in notifications if n.id in inserted}
        for recipient in accepted:
            notification_id = by_recipient.get(recipient.user_id)
            # Na central, o push so sai para o aviso gravado agora: o repetido ja saiu.
            if entry.in_center and notification_id is None:
                continue
            key = (recipient.user_id, entry.module, group_key)
            group = planned.get(key)
            if group is None:
                group = _PlannedGroup(
                    recipient_id=recipient.user_id,
                    entry=entry,
                    group_key=group_key,
                    item_id=item_id,
                    params=params,
                    actor_name=actor_name,
                )
                planned[key] = group
            else:
                # O aviso mais recente do lote da o texto, o autor e o item do push.
                group.entry, group.item_id = entry, item_id
                group.params, group.actor_name = params, actor_name
            group.events += 1
            if notification_id is not None:
                group.notification_ids.append(notification_id)
            if recipient.pending_count is not None:
                group.pending_count = recipient.pending_count

    def _send_pushes(
        self, groups: Iterable[_PlannedGroup], now: datetime, report: DispatchReport
    ) -> None:
        groups = list(groups)
        if not groups:
            return
        since = now - timedelta(days=self._policy.retention_days)
        with self._unit_of_work() as repositories:
            states = {
                id(group): self._group_state(repositories.notifications, group, since)
                for group in groups
            }
            devices = repositories.devices.active_for_users(
                list(dict.fromkeys(group.recipient_id for group in groups)), now
            )

        devices_by_user: dict[str, list[PushDevice]] = {}
        for device in devices:
            devices_by_user.setdefault(device.user_id, []).append(
                PushDevice(
                    id=str(device.id),
                    platform=device.platform,
                    push_token=device.push_token,
                    push_token_hash=device.push_token_hash,
                )
            )

        rejected: list[uuid.UUID] = []
        for group in groups:
            targets = devices_by_user.get(group.recipient_id)
            if not targets:
                continue
            state = states[id(group)]
            entry = group.entry
            card_key = card_key_for(entry.module, group.group_key)
            message = build_push_message(
                entry=entry,
                params=group.params,
                actor_name=group.actor_name,
                item_id=group.item_id,
                target=entry.target(group.item_id, group.params),
                grouped_target=grouped_target(card_key),
                group=state,
                card_key=card_key,
                notification_id=(
                    str(group.notification_ids[-1]) if group.notification_ids else None
                ),
            )
            for device in targets:
                outcome = self._safe_send(device, message)
                if outcome is PushOutcome.SENT:
                    report.pushes_sent += 1
                    continue
                report.pushes_failed += 1
                if outcome is PushOutcome.TOKEN_REJECTED:
                    rejected.append(uuid.UUID(device.id))
                self._log(
                    "WARNING",
                    "Push nao entregue",
                    eventType="push_not_delivered",
                    outcome=str(outcome),
                    platform=device.platform,
                    tokenRef=device.token_ref,
                    type=entry.type,
                )

        if rejected:
            # Token recusado pelo fornecedor: o aparelho deixa de receber (D8).
            with self._unit_of_work() as repositories:
                for device_id in rejected:
                    repositories.devices.delete(device_id)
            report.rejected_tokens += len(rejected)

    def _group_state(self, notifications: Any, group: _PlannedGroup, since: datetime) -> GroupState:
        entry = group.entry
        if not entry.in_center:
            # Fora da central, quem conta e o modulo, em `pendingCount` (D7).
            count = max(group.pending_count or group.events, 1)
            return GroupState(
                count=count, count_by_type={entry.type: count}, new=group.events
            )
        count_by_type = notifications.count_group(
            group.recipient_id, entry.module, group.group_key, since
        )
        count = max(sum(count_by_type.values()), len(group.notification_ids), 1)
        items = notifications.count_group_items(
            group.recipient_id, entry.module, group.group_key, since
        )
        return GroupState(
            count=count,
            count_by_type=count_by_type,
            new=len(group.notification_ids),
            distinct_items=max(items, 1),
        )

    def _safe_send(self, device: PushDevice, message: Any) -> PushOutcome:
        try:
            return self._sender.send(device, message)
        except Exception as exc:  # noqa: BLE001 - a falha do push nao desfaz o aviso (D4)
            self._log(
                "ERROR",
                "Erro inesperado no emissor de push",
                eventType="push_sender_error",
                platform=device.platform,
                tokenRef=device.token_ref,
                errorType=type(exc).__name__,
            )
            return PushOutcome.FAILED

    def _release(self, event: PendingEvent, now: datetime, seconds: int | None = None) -> None:
        delay = (
            timedelta(seconds=seconds)
            if seconds is not None
            else self._policy.retry_delay(event.attempts)
        )
        with self._unit_of_work() as repositories:
            repositories.events.release(event.id, now + delay)

    def _log(self, level: str, message: str, **fields: Any) -> None:
        record = build_log_record(
            level=level, service=SERVICE_NAME, env=self._env, message=message, **fields
        )
        self._logger.log(
            logging.getLevelName(level), json.dumps(record, ensure_ascii=False, default=str)
        )


def _recipients(payload: Mapping[str, Any]) -> list[_Recipient]:
    return [
        _Recipient(user_id=str(item["userId"]), pending_count=item.get("pendingCount"))
        for item in payload.get("recipients") or []
    ]
