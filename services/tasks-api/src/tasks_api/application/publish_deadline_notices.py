"""Passagem da rotina de avisos de prazo (SPEC-037, historia 1; D4 a D10).

Sem fila de agendamento: a cada 60 segundos, a rotina le o estado vigente das tarefas. Por
isso concluir, devolver, excluir ou mudar o prazo nao precisam cancelar nada (FR-002 e
FR-003): a tarefa concluida, devolvida, excluida ou sem prazo nem e candidata.

Em cada pagina, numa transacao so:

1. reserva as candidatas (abertas, com responsavel e prazo, sem a ultima etapa tratada e
   com prazo ate amanha), sem esperar a que outra transacao segura;
2. calcula a etapa devida de cada uma (`domain/deadline_notices.py`);
3. grava a etapa tratada e, quando a etapa sai, o pedido de envio do aviso para o
   responsavel no instante (D9), com `occurredAt` no horario previsto e `groupKey` com o
   tipo e o horario, para os avisos do mesmo horario sairem num push so (D10).

No fim da passagem, os pedidos gravados sao publicados juntos, pelo mesmo caminho dos
avisos de mudanca (D3); o que falhar, a rotina `publish_notifications` repete.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

from tasks_api.application.create_task import utc_now
from tasks_api.application.notice_publisher import publish_after_commit, stage_notices
from tasks_api.application.ports.notification_outbox import (
    ImmediateNotificationPublishing,
)
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.domain.deadline_notices import (
    STAGE_TYPES,
    DeadlineDecision,
    deadline_window_end,
    decide_deadline_notice,
)
from tasks_api.domain.task import Task
from tasks_api.domain.task_notices import TaskNotice

DEFAULT_BATCH_SIZE = 200
DEFAULT_MAX_BATCHES = 50


@dataclass
class DeadlinePassReport:
    """Contagens da passagem, para o log (D17): nunca titulo, descricao nem nome."""

    checked: int = 0
    sent_by_type: Counter[str] = field(default_factory=Counter)
    # Etapa tratada sem aviso: horario antes da ancora ou passado ha mais de 2 horas.
    skipped_late_by_type: Counter[str] = field(default_factory=Counter)
    event_keys: list[str] = field(default_factory=list)


class PublishDeadlineNotices:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        *,
        time_zone: str,
        now: Callable[[], datetime] = utc_now,
        notifications: ImmediateNotificationPublishing | None = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
        max_batches: int = DEFAULT_MAX_BATCHES,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._time_zone = time_zone
        self._now = now
        self._notifications = notifications
        self._batch_size = batch_size
        self._max_batches = max_batches

    def run_pass(self, correlation_id: str | None) -> DeadlinePassReport:
        now = self._now()
        due_until = deadline_window_end(now, self._time_zone)
        report = DeadlinePassReport()
        after: tuple[date, str] | None = None

        for _ in range(self._max_batches):
            with self._unit_of_work() as repositories:
                tasks = repositories.tasks.claim_deadline_candidates(
                    due_until, after, self._batch_size
                )
                for task in tasks:
                    report.checked += 1
                    decision = self._decide(task, now)
                    if decision is None:
                        continue
                    repositories.tasks.set_deadline_notice_stage(task.id, decision.record)
                    notice = deadline_notice(task, decision)
                    if notice is None:
                        report.skipped_late_by_type[STAGE_TYPES[decision.record]] += 1
                        continue
                    report.event_keys.extend(stage_notices(repositories.outbox, [notice], now))
                    report.sent_by_type[notice.type] += 1
            if len(tasks) < self._batch_size:
                break
            last = tasks[-1]
            assert last.due_date is not None
            after = (last.due_date, last.id)

        publish_after_commit(self._notifications, report.event_keys, correlation_id)
        return report

    def _decide(self, task: Task, now: datetime) -> DeadlineDecision | None:
        return decide_deadline_notice(
            due_date=task.due_date,
            due_time=task.due_time,
            anchor=task.notice_anchor_at or task.created_at,
            stage=task.deadline_notice_stage,
            now=now,
            time_zone=self._time_zone,
        )


def deadline_notice(task: Task, decision: DeadlineDecision) -> TaskNotice | None:
    """O aviso da etapa enviada, para o responsavel no instante (D8 a D10)."""

    notification_type = decision.notification_type
    if notification_type is None or decision.scheduled_at is None or task.assignee_id is None:
        return None
    anchor = task.notice_anchor_at or task.created_at
    scheduled_utc = decision.scheduled_at.astimezone(UTC)
    return TaskNotice(
        type=notification_type,
        task_id=task.id,
        recipient_id=task.assignee_id,
        actor_id=None,
        occurred_at=scheduled_utc,
        # Uma vez por tarefa, etapa e ancora: a repeticao volta `duplicate` (D8).
        event_key=f"{task.id}:{notification_type}:{int(anchor.timestamp())}",
        group_key=f"{notification_type}:{scheduled_utc.strftime('%Y-%m-%dT%H:%M:%SZ')}",
    )
