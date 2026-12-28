"""Caso de uso `publishNotifications` (SPEC-040, T028; D3, D4 e D6).

Valida todos os eventos antes de gravar qualquer um (tudo ou nada): o tipo existe no
catalogo e e de um modulo do consumidor, os `params` sao os que o tipo aceita,
`pendingCount` so vem em tipo fora da central e a data nao passa de 5 minutos no futuro.
Depois grava os eventos numa transacao. A chave repetida no modulo nao grava nada e
volta `duplicate` (idempotencia de D3).

O 202 garante que os eventos estao gravados; o despacho vem depois (D4).
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from notifications_api.application.errors import InvalidFieldError
from notifications_api.application.ports.repositories import NewEvent, UnitOfWork
from notifications_api.domain.catalog import (
    Catalog,
    InvalidParamsError,
    modules_for_consumer,
)

OUTCOME_ACCEPTED = "accepted"
OUTCOME_DUPLICATE = "duplicate"
# Tolerancia para a data do fato no futuro (contrato, `occurredAt`).
MAX_FUTURE_SKEW = timedelta(minutes=5)
REASON_INVALID_FORMAT = "invalid_format"


@dataclass(frozen=True, slots=True)
class RecipientCommand:
    user_id: str
    pending_count: int | None = None


@dataclass(frozen=True, slots=True)
class EventCommand:
    """Um `NotificationEvent` do contrato, ja com os tipos de dado conferidos."""

    event_key: str
    type: str
    occurred_at: datetime
    recipients: tuple[RecipientCommand, ...]
    item_id: str
    actor_id: str | None = None
    group_key: str | None = None
    params: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PublishResult:
    event_key: str
    outcome: str
    # Evento gravado agora; `None` no `duplicate`. Usado pelo despacho imediato (D4).
    event_id: uuid.UUID | None = None


class PublishNotifications:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        catalog: Catalog,
        now: Callable[[], datetime],
    ) -> None:
        self._unit_of_work = unit_of_work
        self._catalog = catalog
        self._now = now

    def __call__(
        self, events: Sequence[EventCommand], consumer: str | None
    ) -> list[PublishResult]:
        """Publica os eventos; `consumer` e `None` onde o token de servico e dispensado."""

        received_at = self._now()
        new_events = [
            self._validate(index, event, consumer, received_at)
            for index, event in enumerate(events)
        ]

        results: list[PublishResult] = []
        with self._unit_of_work() as repositories:
            for new_event in new_events:
                event_id = repositories.events.add(new_event, received_at)
                results.append(
                    PublishResult(
                        event_key=new_event.event_key,
                        outcome=OUTCOME_DUPLICATE if event_id is None else OUTCOME_ACCEPTED,
                        event_id=event_id,
                    )
                )
        return results

    def _validate(
        self, index: int, event: EventCommand, consumer: str | None, now: datetime
    ) -> NewEvent:
        prefix = f"events[{index}]"
        if event.type not in self._catalog:
            raise InvalidFieldError(f"{prefix}.type", REASON_INVALID_FORMAT)
        entry = self._catalog.get(event.type)
        # Cada consumidor so publica os tipos dos modulos dele (D6).
        if consumer is not None and entry.module not in modules_for_consumer(consumer):
            raise InvalidFieldError(f"{prefix}.type", REASON_INVALID_FORMAT)

        try:
            entry.validate_params(event.params)
        except InvalidParamsError as exc:
            raise InvalidFieldError(f"{prefix}.params.{exc.param}", exc.reason) from None

        # Quem conta o grupo e o servidor, nos tipos da central (D7).
        if entry.in_center:
            for position, recipient in enumerate(event.recipients):
                if recipient.pending_count is not None:
                    raise InvalidFieldError(f"{prefix}.recipients[{position}].pendingCount")

        if event.occurred_at > now + MAX_FUTURE_SKEW:
            raise InvalidFieldError(f"{prefix}.occurredAt", REASON_INVALID_FORMAT)

        return NewEvent(
            module=entry.module,
            event_key=event.event_key,
            type=event.type,
            occurred_at=event.occurred_at,
            payload=_payload(event),
        )


def _payload(event: EventCommand) -> dict[str, Any]:
    """Os dados do evento como recebidos, sem os campos ausentes (data-model.md)."""

    payload: dict[str, Any] = {
        "recipients": [
            {"userId": recipient.user_id}
            | (
                {"pendingCount": recipient.pending_count}
                if recipient.pending_count is not None
                else {}
            )
            for recipient in event.recipients
        ],
        "itemId": event.item_id,
        "params": dict(event.params),
    }
    if event.actor_id is not None:
        payload["actorId"] = event.actor_id
    if event.group_key is not None:
        payload["groupKey"] = event.group_key
    return payload
