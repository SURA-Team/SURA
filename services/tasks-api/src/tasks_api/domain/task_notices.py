"""Avisos do que muda na tarefa: tipo, destinatario e autor (SPEC-037, historia 2; D8 e D9).

Regras puras, sem banco nem HTTP (data-model.md, "Transicoes dos avisos de mudanca"):

| Fato | Tipo | Destinatario | Autor |
| --- | --- | --- | --- |
| Criar tarefa para um colega | `tasks.taskAssigned` | Responsavel | Quem criou |
| Trocar o responsavel (`updateTask`) | `tasks.taskAssigned` | Novo responsavel | Quem trocou |
| Trocar o responsavel (`updateTask`) | `tasks.taskReassigned` | Antigo responsavel | Quem trocou |
| Transferir na reconciliacao | `tasks.taskAssigned` | Novo responsavel | Nenhum (sistema) |
| Concluir | `tasks.taskCompleted` | Quem criou | Quem concluiu |
| Devolver | `tasks.taskReturned` | Quem criou | Quem devolveu |
| Mudar o prazo (`updateTask`) | `tasks.dueDateChanged` | Responsavel | Quem mudou |

A reabertura e a edicao do titulo ou da descricao nao geram aviso (cenario 2.7). Quem e o
proprio autor nao e avisado (FR-005). Quem ganha a tarefa na mesma edicao em que o prazo
muda recebe so a atribuicao: o prazo ja vem no detalhe que ela abre.

A chave do evento e `{tarefa}:{tipo}:{versao}` (D8): a versao da tarefa soma 1 a cada
alteracao, e a repeticao do mesmo pedido volta `duplicate` no Servico de Notificacoes.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from tasks_api.domain.task import Task, TaskStatus

TASK_ASSIGNED = "tasks.taskAssigned"
TASK_COMPLETED = "tasks.taskCompleted"
TASK_RETURNED = "tasks.taskReturned"
TASK_REASSIGNED = "tasks.taskReassigned"
DUE_DATE_CHANGED = "tasks.dueDateChanged"


@dataclass(frozen=True, slots=True)
class TaskNotice:
    """Um aviso de tarefa para uma pessoa; so identificadores, nunca o titulo (D2)."""

    type: str
    task_id: str
    recipient_id: str
    actor_id: str | None
    occurred_at: datetime
    event_key: str
    group_key: str | None = None


def change_notice(
    notification_type: str,
    task: Task,
    recipient_id: str | None,
    actor_id: str | None,
    occurred_at: datetime,
) -> TaskNotice | None:
    """O aviso de mudanca, ou `None` sem destinatario ou quando ele e o proprio autor."""

    if recipient_id is None or recipient_id == actor_id:
        return None
    return TaskNotice(
        type=notification_type,
        task_id=task.id,
        recipient_id=recipient_id,
        actor_id=actor_id,
        occurred_at=occurred_at,
        event_key=f"{task.id}:{notification_type}:{task.version}",
    )


def creation_notices(task: Task) -> list[TaskNotice]:
    """Criar para um colega avisa o responsavel (cenario 2.1); o lembrete, ninguem."""

    notice = change_notice(
        TASK_ASSIGNED, task, task.assignee_id, task.created_by, task.created_at
    )
    return [notice] if notice is not None else []


def update_notices(before: Task, after: Task, actor_id: str, now: datetime) -> list[TaskNotice]:
    """Troca de responsavel e mudanca de prazo (cenarios 2.1, 2.4 e 2.5).

    `after` e a tarefa gravada, com a versao nova. Titulo e descricao nao avisam ninguem.
    """

    notices: list[TaskNotice | None] = []
    if after.assignee_id != before.assignee_id:
        notices.append(change_notice(TASK_ASSIGNED, after, after.assignee_id, actor_id, now))
        notices.append(
            change_notice(TASK_REASSIGNED, after, before.assignee_id, actor_id, now)
        )
    elif (before.due_date, before.due_time) != (after.due_date, after.due_time):
        notices.append(
            change_notice(DUE_DATE_CHANGED, after, after.assignee_id, actor_id, now)
        )
    return [notice for notice in notices if notice is not None]


def status_notices(before: Task, after: Task, actor_id: str, now: datetime) -> list[TaskNotice]:
    """Concluir avisa quem criou (cenario 2.2); andamento e reabertura, ninguem (2.7)."""

    if after.status is not TaskStatus.DONE or before.status is TaskStatus.DONE:
        return []
    notice = change_notice(TASK_COMPLETED, after, after.created_by, actor_id, now)
    return [notice] if notice is not None else []


def return_notices(after: Task, actor_id: str, now: datetime) -> list[TaskNotice]:
    """Devolver avisa quem criou (cenario 2.3), sem o motivo no aviso (D2)."""

    notice = change_notice(TASK_RETURNED, after, after.created_by, actor_id, now)
    return [notice] if notice is not None else []


def system_assignment_notices(before: Task, after: Task) -> list[TaskNotice]:
    """A reconciliacao passou a tarefa a outra pessoa: so o novo responsavel e avisado,
    sem autor (cenario 2.1; transferencia, DEC-024)."""

    if after.assignee_id is None or after.assignee_id == before.assignee_id:
        return []
    notice = change_notice(TASK_ASSIGNED, after, after.assignee_id, None, after.updated_at)
    return [notice] if notice is not None else []
