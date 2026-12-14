"""Caso de uso `getTask`: a tarefa para quem a ve (SPEC-035, T038; D4 e ADR-047).

A regra de quem ve fica em `visible_task.py` (SPEC-036, D21). O gestor organizacional ve a
equipe pelo Painel da equipe, na SPEC-038.
"""

from __future__ import annotations

from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task


class GetTask:
    def __init__(self, unit_of_work: UnitOfWork, audit_trail: AuditTrail) -> None:
        self._unit_of_work = unit_of_work
        self._audit = audit_trail

    def __call__(
        self, principal: Principal, task_id: str, *, correlation_id: str | None
    ) -> Task:
        return read_visible_task(
            self._unit_of_work, self._audit, principal, task_id, correlation_id=correlation_id
        )
