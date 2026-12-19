"""Quem pode fazer cada acao na tarefa, pelo papel e pelo estado dela (SPEC-036, D5 a D9).

A permissao `tasks.tasks.update` nao decide isso: ela so deixa a pessoa alterar as proprias
tarefas. Aqui ficam as regras puras, sem banco nem HTTP. A acao recusada vira HTTP 409
`TASK_ACTION_NOT_ALLOWED` (D8); quem nao ve a tarefa recebe 404 antes de chegar aqui.
"""

from __future__ import annotations

from enum import Enum, StrEnum

from tasks_api.domain.task import Task, TaskStatus


class TaskRole(StrEnum):
    """Papel de quem pede na tarefa; no lembrete, a mesma pessoa tem os dois."""

    CREATOR = "creator"
    ASSIGNEE = "assignee"


class ActionDecision(Enum):
    """Resposta das regras; so `NOT_ALLOWED` e falso, para `if not can_edit(...)` valer."""

    ALLOWED = "allowed"
    NOT_ALLOWED = "not_allowed"
    # A tarefa ja esta no status pedido: nao ha o que gravar (toque duplo, D4).
    NO_CHANGE = "no_change"

    def __bool__(self) -> bool:
        return self is not ActionDecision.NOT_ALLOWED


_CREATOR_OR_ASSIGNEE = frozenset({TaskRole.CREATOR, TaskRole.ASSIGNEE})
_ASSIGNEE = frozenset({TaskRole.ASSIGNEE})

# (de, para) -> papeis que podem; o par que nao esta aqui nao e permitido (D7).
STATUS_TRANSITIONS: dict[tuple[TaskStatus, TaskStatus], frozenset[TaskRole]] = {
    (TaskStatus.TODO, TaskStatus.IN_PROGRESS): _ASSIGNEE,
    (TaskStatus.IN_PROGRESS, TaskStatus.TODO): _ASSIGNEE,
    (TaskStatus.TODO, TaskStatus.DONE): _CREATOR_OR_ASSIGNEE,
    (TaskStatus.IN_PROGRESS, TaskStatus.DONE): _CREATOR_OR_ASSIGNEE,
    (TaskStatus.DONE, TaskStatus.TODO): _CREATOR_OR_ASSIGNEE,
}


def roles_of(task: Task, actor_id: str) -> frozenset[TaskRole]:
    """Os papeis de quem pede; vazio para quem nao tem nenhum."""

    roles = set()
    if actor_id == task.created_by:
        roles.add(TaskRole.CREATOR)
    if actor_id == task.assignee_id:
        roles.add(TaskRole.ASSIGNEE)
    return frozenset(roles)


def can_edit(task: Task, actor_id: str) -> ActionDecision:
    """Editar titulo, descricao, prazo e responsavel: so quem criou (FR-007, D6)."""

    return _decision(TaskRole.CREATOR in roles_of(task, actor_id))


def can_change_status(task: Task, actor_id: str, target: TaskStatus) -> ActionDecision:
    """A tabela de transicoes da D7; o mesmo status, para quem tem papel, nao muda nada."""

    roles = roles_of(task, actor_id)
    if roles and task.status is target:
        return ActionDecision.NO_CHANGE
    return _decision(bool(roles & STATUS_TRANSITIONS.get((task.status, target), frozenset())))


def can_return(task: Task, actor_id: str) -> ActionDecision:
    """Devolver: so o responsavel, a tarefa de outra pessoa, nao concluida (FR-009, D5)."""

    return _decision(
        TaskRole.ASSIGNEE in roles_of(task, actor_id)
        and not task.reminder
        and task.status is not TaskStatus.DONE
    )


def can_delete(task: Task, actor_id: str) -> ActionDecision:
    """Excluir: so o lembrete, por quem o criou (FR-010, D9)."""

    return _decision(TaskRole.CREATOR in roles_of(task, actor_id) and task.reminder)


def _decision(allowed: bool) -> ActionDecision:
    return ActionDecision.ALLOWED if allowed else ActionDecision.NOT_ALLOWED
