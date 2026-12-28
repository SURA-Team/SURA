"""Montagem dos eventos de aviso e gravacao no pedido de envio (SPEC-037, D2, D3 e D8).

O evento leva so identificadores: o tipo, a tarefa (`itemId`), quem recebe, quem agiu e a
hora, nunca o titulo, a descricao nem o motivo da devolucao (FR-007; ADR-061, item 5). O
pedido e gravado na transacao do fato, pelo `outbox` da unidade de trabalho, e as chaves
voltam para quem chama publicar logo depois do commit (SC-002).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from datetime import datetime

from sura_common.notifications import NotificationEvent, NotificationRecipient

from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
    NotificationOutboxWriter,
)
from tasks_api.domain.task_notices import TaskNotice


def to_event(notice: TaskNotice) -> NotificationEvent:
    """O `NotificationEvent` do contrato de Notificacoes, sem `params` (D2)."""

    return NotificationEvent(
        event_key=notice.event_key,
        type=notice.type,
        occurred_at=notice.occurred_at,
        recipients=(NotificationRecipient(notice.recipient_id),),
        item_id=notice.task_id,
        actor_id=notice.actor_id,
        group_key=notice.group_key,
    )


def stage_notices(
    outbox: NotificationOutboxWriter, notices: Iterable[TaskNotice], now: datetime
) -> list[str]:
    """Grava os pedidos na transacao aberta e devolve as chaves, para publicar depois."""

    keys: list[str] = []
    for notice in notices:
        outbox.stage(to_event(notice), now)
        keys.append(notice.event_key)
    return keys


def publish_after_commit(
    publisher: ImmediateNotificationPublishing | None,
    event_keys: Sequence[str],
    correlation_id: str | None,
) -> None:
    """Publica na hora o que a alteracao gravou; sem publicador, fica para a rotina."""

    if publisher is not None and event_keys:
        publisher.publish_now(event_keys, correlation_id)
