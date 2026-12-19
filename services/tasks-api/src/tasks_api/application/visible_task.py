"""Leitura da tarefa com a regra de quem ve (SPEC-036, D21; ADR-047).

A tarefa e vista por quem a criou e pelo responsavel; a devolvida, so por quem a criou. A
terceira via e a do gestor organizacional do responsavel (SPEC-038, D5; ADR-061, item 3): ele
le a tarefa atribuida a alguem da equipe dele agora, nunca o lembrete, e nao ganha acao
nenhuma, porque as acoes saem do papel na tarefa (`task_actions.py`): a alteracao dele numa
tarefa que nao criou e HTTP 409. A equipe e conferida a cada pedido; Estrutura ou Usuarios
fora do ar devolvem HTTP 503 (*fail closed*), e a recusa vai para a auditoria antes do 503.

Para qualquer outra pessoa, para a inexistente e para a excluida, o erro e o mesmo: "nao
encontrada" (HTTP 404 `TASK_NOT_FOUND`). Quando a tarefa existe e quem pede nao a ve, o
evento de seguranca `TaskAccessDenied` vai para a auditoria (ADR-008). Vale na consulta e
em toda alteracao, antes da conferencia da versao (D4).
"""

from __future__ import annotations

from uuid import uuid4

from tasks_api.application.create_task import TASK_RESOURCE
from tasks_api.application.errors import DependencyUnavailableError, TaskNotFoundError
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.team_scope import TeamScope
from tasks_api.domain.audit import AuditAction, AuditEvent
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task
from tasks_api.domain.task_actions import roles_of


def read_visible_task(
    unit_of_work: UnitOfWork,
    audit_trail: AuditTrail,
    principal: Principal,
    task_id: str,
    *,
    correlation_id: str | None,
    team: TeamScope | None = None,
) -> Task:
    """A tarefa, numa unidade de trabalho propria, ou `TaskNotFoundError`.

    `team`, quando informado, abre a terceira via, a do gestor do responsavel.
    """

    with unit_of_work() as repos:
        task = repos.tasks.get(task_id)

    # A excluida responde como a inexistente, sem evento: para quem pede, ela nao existe.
    if task is None or task.deleted_at is not None:
        raise TaskNotFoundError

    # Sem usuario, ninguem ve: o responsavel nulo da devolvida nao pode casar com ele.
    if principal.user_id is not None and roles_of(task, principal.user_id):
        return task
    try:
        allowed = principal.user_id is not None and _read_by_manager(
            task, principal.user_id, team, correlation_id
        )
    except DependencyUnavailableError:
        # Sem a equipe, o acesso fecha (503), mas a tentativa negada fica na auditoria.
        _record_denied(audit_trail, principal, task, correlation_id)
        raise
    if not allowed:
        _record_denied(audit_trail, principal, task, correlation_id)
        raise TaskNotFoundError

    return task


def _record_denied(
    audit_trail: AuditTrail, principal: Principal, task: Task, correlation_id: str | None
) -> None:
    audit_trail.record(
        AuditEvent(
            event_id=str(uuid4()),
            action=AuditAction.TASK_ACCESS_DENIED,
            resource_type=TASK_RESOURCE,
            resource_id=task.id,
            user_id=principal.user_id,
            correlation_id=correlation_id,
            success=False,
        )
    )


def _read_by_manager(
    task: Task, actor_id: str, team: TeamScope | None, correlation_id: str | None
) -> bool:
    """O gestor da unidade do responsavel le a tarefa atribuida, nunca o lembrete."""

    if team is None or task.assignee_id is None or task.reminder:
        return False
    return team.reads(actor_id, task.assignee_id, correlation_id)
