"""Avisos de prazo: horarios das etapas e a etapa devida (SPEC-037, D5 a D7).

Regras puras, sem banco nem relogio. Tres etapas, no fuso `TASKS_TIME_ZONE` (D6), com o
prazo gravado como data e hora local (SPEC-035, D7):

| Etapa | Tipo | Horario previsto |
| --- | --- | --- |
| 1 | `tasks.dueEve` | 9h do dia anterior ao prazo |
| 2 | `tasks.dueToday` | 9h do dia do prazo sem hora; a hora do prazo menos 1 hora |
| 3 | `tasks.taskOverdue` | a hora do prazo; 9h do dia seguinte ao prazo sem hora |

A cada passagem, as etapas maiores que a gravada cujo horario ja chegou sao candidatas. Sai
so a mais avancada delas, e so se o horario for depois da ancora e de no maximo 2 horas
atras: o aviso de horario que ja passou nao sai atrasado (casos de borda do `spec.md`). A
etapa gravada e a mais avancada das candidatas, enviada ou nao (D7): uma queda da rotina
nao manda a "vespera" depois do "atraso".

A ancora e a etapa voltam ao comeco quando a tarefa nasce, quando o prazo muda, quando ela
e reaberta e quando o responsavel muda (data-model.md, "Quando a ancora e a etapa mudam").

O pedido de envio que espera repeticao e conferido de novo antes de cada tentativa
(`is_still_due`): a tarefa pode ter mudado, ou o horario ter passado, desde que ele foi
gravado (FR-002 e FR-003).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from enum import IntEnum
from zoneinfo import ZoneInfo

from tasks_api.domain.task import Task, TaskStatus

# Hora dos avisos de vespera e do dia sem hora (decisao da PO de 2026-12-02) e do atraso
# do prazo sem hora (pendencia P2 do plano, com a recomendacao de 9h).
NOTICE_HOUR = time(9, 0)
# Antecedencia do aviso do dia quando o prazo tem hora.
DUE_TODAY_LEAD = timedelta(hours=1)
# O horario passado ha mais tempo que isso nao sai (D7).
LATE_TOLERANCE = timedelta(hours=2)

DUE_EVE = "tasks.dueEve"
DUE_TODAY = "tasks.dueToday"
TASK_OVERDUE = "tasks.taskOverdue"


class DeadlineStage(IntEnum):
    """`tasks.deadline_notice_stage`: a ultima etapa tratada para a ancora atual."""

    NONE = 0
    EVE = 1
    TODAY = 2
    OVERDUE = 3


STAGE_TYPES: dict[DeadlineStage, str] = {
    DeadlineStage.EVE: DUE_EVE,
    DeadlineStage.TODAY: DUE_TODAY,
    DeadlineStage.OVERDUE: TASK_OVERDUE,
}


DEADLINE_TYPES = frozenset(STAGE_TYPES.values())
TYPE_STAGES: dict[str, DeadlineStage] = {kind: stage for stage, kind in STAGE_TYPES.items()}


@dataclass(frozen=True, slots=True)
class DeadlineDecision:
    """O que a passagem faz com a tarefa: a etapa a enviar (ou nenhuma) e a gravar."""

    record: DeadlineStage
    send: DeadlineStage | None = None
    # Horario previsto da etapa enviada, em UTC: `occurredAt` do evento (D8).
    scheduled_at: datetime | None = None

    @property
    def notification_type(self) -> str | None:
        return STAGE_TYPES[self.send] if self.send is not None else None


def stage_times(
    due_date: date, due_time: time | None, time_zone: str
) -> dict[DeadlineStage, datetime]:
    """Horario previsto de cada etapa, com fuso (D6)."""

    zone = ZoneInfo(time_zone)

    def local(day: date, hour: time) -> datetime:
        return datetime.combine(day, hour, tzinfo=zone)

    eve = local(due_date - timedelta(days=1), NOTICE_HOUR)
    if due_time is None:
        today = local(due_date, NOTICE_HOUR)
        overdue = local(due_date + timedelta(days=1), NOTICE_HOUR)
    else:
        due = local(due_date, due_time)
        # 1 hora de relogio, e nao de calendario: a conta em UTC vale tambem no dia em que
        # o fuso entra ou sai do horario de verao.
        today = (due.astimezone(UTC) - DUE_TODAY_LEAD).astimezone(zone)
        overdue = due
    return {DeadlineStage.EVE: eve, DeadlineStage.TODAY: today, DeadlineStage.OVERDUE: overdue}


def decide_deadline_notice(
    *,
    due_date: date | None,
    due_time: time | None,
    anchor: datetime,
    stage: int,
    now: datetime,
    time_zone: str,
) -> DeadlineDecision | None:
    """A etapa devida agora; `None` quando nada muda (sem prazo ou nenhum horario chegou)."""

    if due_date is None:
        return None
    times = stage_times(due_date, due_time, time_zone)
    candidates = [
        candidate
        for candidate in DeadlineStage
        if candidate > stage and candidate in times and times[candidate] <= now
    ]
    if not candidates:
        return None

    record = max(candidates)
    # Os horarios crescem com a etapa: se a mais avancada nao serve, nenhuma serve.
    scheduled = times[record]
    if scheduled > anchor and now - scheduled <= LATE_TOLERANCE:
        return DeadlineDecision(record=record, send=record, scheduled_at=scheduled)
    return DeadlineDecision(record=record)


def deadline_window_end(now: datetime, time_zone: str) -> date:
    """Ultimo prazo que pode ter etapa vencida: amanha, no fuso (a vespera e o dia antes).

    O aviso do dia de um prazo de amanha com hora logo depois da meia-noite cai ainda hoje,
    e tambem fica dentro da janela.
    """

    return now.astimezone(ZoneInfo(time_zone)).date() + timedelta(days=1)


def deadline_event_key(task: Task, notification_type: str) -> str:
    """Uma chave por tarefa, etapa e ancora: a repeticao volta `duplicate` (D8)."""

    anchor = task.notice_anchor_at or task.created_at
    return f"{task.id}:{notification_type}:{int(anchor.timestamp())}"


def is_still_due(
    task: Task | None,
    *,
    event_key: str,
    notification_type: str,
    recipient_id: str,
    scheduled_at: datetime,
    now: datetime,
) -> bool:
    """O aviso de prazo ja gravado ainda pode sair (FR-002, FR-003 e D7)?

    Nao quando a tarefa foi concluida, devolvida, excluida ou passada a outra pessoa, quando
    a ancora mudou (outro prazo ou reabertura), quando a rotina ja gravou uma etapa mais
    avancada (o "vence hoje" nao sai junto com o "venceu", D7) nem quando o horario passou
    da tolerancia.
    """

    if task is None or task.deleted_at is not None or task.status is TaskStatus.DONE:
        return False
    if task.assignee_id != recipient_id:
        return False
    if deadline_event_key(task, notification_type) != event_key:
        return False
    if task.deadline_notice_stage > TYPE_STAGES[notification_type]:
        return False
    return now - scheduled_at <= LATE_TOLERANCE


def needs_rearm(before: Task, after: Task) -> bool:
    """Os avisos de prazo voltam a valer a partir de agora (data-model.md, D5)?

    Sim quando o prazo muda, quando a tarefa e reaberta e quando ganha outro responsavel. A
    tarefa devolvida, sem responsavel, nao tem avisos de prazo (D9): nao precisa de ancora.
    """

    if (before.due_date, before.due_time) != (after.due_date, after.due_time):
        return True
    if before.status is TaskStatus.DONE and after.status is not TaskStatus.DONE:
        return True
    return after.assignee_id is not None and after.assignee_id != before.assignee_id


def rearm(task: Task, now: datetime) -> Task:
    """A tarefa com os avisos de prazo armados de novo: ancora agora e etapa zero."""

    return replace(task, notice_anchor_at=now, deadline_notice_stage=DeadlineStage.NONE)


def rearm_if_needed(before: Task, after: Task, now: datetime) -> Task:
    return rearm(after, now) if needs_rearm(before, after) else after
