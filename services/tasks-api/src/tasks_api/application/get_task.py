"""Caso de uso `getTask`: a tarefa para quem a ve (SPEC-035, T038; D4 e ADR-047).

A regra de quem ve fica em `visible_task.py` (SPEC-036, D21), com a terceira via do gestor
organizacional do responsavel, so para leitura (SPEC-038, D5).

Com a tarefa vao quem criou, o responsavel e, na devolvida, quem devolveu, com nome, cargo e
foto (SPEC-036, T046; D10 e D23). A consulta as pessoas sai fora da transacao, e a falha dela
nao derruba a leitura da tarefa.
"""

from __future__ import annotations

from dataclasses import dataclass

from tasks_api.application.ports.audit_trail import AuditTrail
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.task_people import TaskPeople, TaskPersonView
from tasks_api.application.team_scope import TeamScope
from tasks_api.application.visible_task import read_visible_task
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task


@dataclass(frozen=True, slots=True)
class TaskDetailView:
    """A tarefa e as pessoas dela que foram encontradas, por identificador."""

    task: Task
    people: dict[str, TaskPersonView]


class GetTask:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        audit_trail: AuditTrail,
        people: TaskPeople,
        *,
        team: TeamScope | None = None,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._audit = audit_trail
        self._people = people
        self._team = team

    def __call__(
        self,
        principal: Principal,
        task_id: str,
        *,
        access_token: str | None,
        correlation_id: str | None,
    ) -> TaskDetailView:
        task = read_visible_task(
            self._unit_of_work,
            self._audit,
            principal,
            task_id,
            correlation_id=correlation_id,
            team=self._team,
        )
        person_ids = (task.created_by, task.assignee_id, task.returned_by)
        people = self._people(
            [person_id for person_id in person_ids if person_id is not None],
            with_photos=True,
            with_job_titles=True,
            access_token=access_token,
            correlation_id=correlation_id,
        )
        return TaskDetailView(task, people)
