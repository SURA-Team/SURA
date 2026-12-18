"""Leitura da tarefa com a regra de quem ve (SPEC-036, D21; ADR-047).

A tarefa e vista so por quem a criou e pelo responsavel; a devolvida, so por quem a criou.
Para qualquer outra pessoa, para a inexistente e para a excluida, o erro e o mesmo: "nao
encontrada" (HTTP 404 `TASK_NOT_FOUND`). Quando a tarefa existe e quem pede nao a ve, o
evento de seguranca `TaskAccessDenied` vai para a auditoria (ADR-008). Vale na consulta e
em toda alteracao, antes da conferencia da versao (D4).
"""

from __future__ import annotations

from uuid import uuid4

from tasks_api.application.create_task import TASK_RESOURCE
from tasks_api.application.errors import TaskNotFoundError
from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.repositories import UnitOfWork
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
) -> Task:
    """A tarefa, numa unidade de trabalho propria, ou `TaskNotFoundError`."""

    with unit_of_work() as repos:
        task = repos.tasks.get(task_id)

    # A excluida responde como a inexistente, sem evento: para quem pede, ela nao existe.
    if task is None or task.deleted_at is not None:
        raise TaskNotFoundError

    # Sem usuario, ninguem ve: o responsavel nulo da devolvida nao pode casar com ele.
    if principal.user_id is None or not roles_of(task, principal.user_id):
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
        raise TaskNotFoundError

    return task
