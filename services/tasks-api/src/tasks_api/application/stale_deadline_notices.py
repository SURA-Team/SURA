"""Avisos de prazo que deixaram de valer enquanto esperavam o envio (SPEC-037, FR-002).

O pedido de envio gravado pela rotina de prazo e repetido ate o Servico de Notificacoes
aceitar (D3). Nesse meio-tempo, a tarefa pode ser concluida, devolvida, excluida, passada a
outra pessoa ou ganhar outro prazo, e o horario previsto pode passar da tolerancia (D7).
Antes de cada tentativa, o estado vigente da tarefa diz quais pedidos ainda saem. Os avisos
de mudanca contam um fato que ja aconteceu e nao passam por aqui.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from tasks_api.application.ports.notification_outbox import OutboxEntry
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.domain.deadline_notices import DEADLINE_TYPES, is_still_due


class StaleDeadlineNotices:
    """Le as tarefas dos avisos de prazo e aponta os que nao podem mais sair."""

    def __init__(self, unit_of_work: UnitOfWork) -> None:
        self._unit_of_work = unit_of_work

    def keys_of(self, entries: Sequence[OutboxEntry], now: datetime) -> list[str]:
        events = [entry.event for entry in entries if entry.event.type in DEADLINE_TYPES]
        if not events:
            return []
        with self._unit_of_work() as repositories:
            tasks = repositories.tasks.get_many({event.item_id for event in events})
        return [
            event.event_key
            for event in events
            if not is_still_due(
                tasks.get(event.item_id),
                event_key=event.event_key,
                notification_type=event.type,
                recipient_id=event.recipients[0].user_id,
                scheduled_at=event.occurred_at,
                now=now,
            )
        ]
