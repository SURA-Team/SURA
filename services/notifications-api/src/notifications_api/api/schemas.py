"""Entradas e saidas do contrato de Notificacoes, em camelCase (ADR-010).

Campo desconhecido e `null` explicito sao recusados (`additionalProperties: false` e
campos sem `nullable` no contrato): os opcionais tem o tipo sem `None` e o padrao `None`,
que o Pydantic nao valida. Os tipos de aviso e os `params` de cada um sao conferidos pelo
catalogo, na aplicacao (D6), e nao por uma lista fixa aqui: o tipo novo entra so pelo
catalogo (SC-005).
"""

from __future__ import annotations

from typing import Annotated

from pydantic import AwareDatetime, Field, StrictInt, StringConstraints

from notifications_api.api.validation import StrictModel
from notifications_api.application.publish_notifications import (
    EventCommand,
    PublishResult,
    RecipientCommand,
)

IdentifierStr = Annotated[str, StringConstraints(min_length=1, max_length=64)]
EventKeyStr = Annotated[str, StringConstraints(min_length=1, max_length=128)]
ParamValue = Annotated[str, StringConstraints(max_length=300)]
# `int32` do contrato.
INT32_MAX = 2_147_483_647


class NotificationRecipientInput(StrictModel):
    userId: IdentifierStr
    pendingCount: Annotated[StrictInt, Field(ge=1, le=INT32_MAX)] = None  # type: ignore[assignment]


class NotificationEventInput(StrictModel):
    eventKey: EventKeyStr
    type: Annotated[str, StringConstraints(min_length=1, max_length=64)]
    occurredAt: AwareDatetime
    actorId: IdentifierStr = None  # type: ignore[assignment]
    recipients: Annotated[list[NotificationRecipientInput], Field(min_length=1, max_length=500)]
    itemId: IdentifierStr
    groupKey: EventKeyStr = None  # type: ignore[assignment]
    params: Annotated[dict[str, ParamValue], Field(max_length=10)] = None  # type: ignore[assignment]

    def to_command(self) -> EventCommand:
        return EventCommand(
            event_key=self.eventKey,
            type=self.type,
            occurred_at=self.occurredAt,
            actor_id=self.actorId,
            recipients=tuple(
                RecipientCommand(user_id=recipient.userId, pending_count=recipient.pendingCount)
                for recipient in self.recipients
            ),
            item_id=self.itemId,
            group_key=self.groupKey,
            params=dict(self.params or {}),
        )


class PublishNotificationsInput(StrictModel):
    events: Annotated[list[NotificationEventInput], Field(min_length=1, max_length=100)]


def present_publish_results(results: list[PublishResult]) -> dict[str, object]:
    """`data` de `PublishNotificationsEnvelope`: um resultado por evento, na ordem do pedido."""

    return {
        "results": [
            {"eventKey": result.event_key, "outcome": result.outcome} for result in results
        ]
    }
