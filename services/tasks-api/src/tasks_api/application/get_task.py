"""Caso de uso `getTask`: quem ve a tarefa (SPEC-035, T038; D4 e ADR-047).

A tarefa e vista so por quem a criou e pelo responsavel. Para qualquer outra pessoa, para
a inexistente e para o lembrete excluido na inativacao, o erro e o mesmo: "nao
encontrada" (HTTP 404 `TASK_NOT_FOUND`). Quando a tarefa existe e quem pede nao a ve, o
evento de seguranca `TaskAccessDenied` vai para a auditoria (ADR-008). O gestor
organizacional ve a equipe pelo Painel da equipe, na SPEC-038.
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


class GetTask:
    def __init__(self, unit_of_work: UnitOfWork, audit_trail: AuditTrail) -> None:
        self._unit_of_work = unit_of_work
        self._audit = audit_trail

    def __call__(
        self, principal: Principal, task_id: str, *, correlation_id: str | None
    ) -> Task:
        with self._unit_of_work() as repos:
            task = repos.tasks.get(task_id)

        # A excluida responde como a inexistente, sem evento: para quem pede, ela nao existe.
        if task is None or task.deleted_at is not None:
            raise TaskNotFoundError

        if principal.user_id not in (task.created_by, task.assignee_id):
            self._audit.record(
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
