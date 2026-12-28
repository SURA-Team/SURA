"""Caso de uso `listMyTasks`: um bloco de Minhas tarefas (SPEC-036, T027; D3, D10 e D17).

O grupo, o atraso, a ordem e as contagens saem do mesmo instante, lido uma vez e levado ao
fuso `TASKS_TIME_ZONE` (D11). As contagens vem antes da pagina: elas dizem qual e a ultima
pagina, e a pagina pedida alem dela devolve a ultima (contrato, `Page`).

O item leva so a pessoa que o bloco mostra, com o nome e sem foto, numa chamada a Usuarios
por pagina, fora da transacao. Sem Usuarios, a lista sai sem as pessoas (ADR-015).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from tasks_api.application.create_task import utc_now
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.task_people import TaskPeople, TaskPersonView
from tasks_api.domain.my_tasks import (
    COMPLETED_WINDOW,
    BoxCounts,
    TaskBox,
    TaskSection,
    shown_person_id,
)
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import DueGroup, Task, due_group, is_overdue


@dataclass(frozen=True, slots=True)
class TaskListItemView:
    """Item da lista; `person` e a pessoa que o bloco mostra, quando encontrada."""

    task: Task
    overdue: bool
    due_group: DueGroup | None
    person: TaskPersonView | None


@dataclass(frozen=True, slots=True)
class TaskListPageView:
    box: TaskBox
    items: tuple[TaskListItemView, ...]
    counts: BoxCounts
    page: int
    page_size: int
    total_items: int
    total_pages: int


class ListMyTasks:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        people: TaskPeople,
        *,
        time_zone: str,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._people = people
        self._time_zone = time_zone
        self._now = now

    def __call__(
        self,
        principal: Principal,
        *,
        box: TaskBox,
        section: TaskSection,
        page: int,
        page_size: int,
        correlation_id: str | None,
    ) -> TaskListPageView:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"

        now = self._now()
        local_now = now.astimezone(ZoneInfo(self._time_zone))
        today = local_now.date()
        # No minuto, como em `is_overdue`: o prazo das 14:00 so vence as 14:01.
        now_time = local_now.time().replace(second=0, microsecond=0)
        completed_since = now - COMPLETED_WINDOW

        tasks: list[Task] = []
        with self._unit_of_work() as repos:
            counts = repos.tasks.count_by_box(
                actor_id,
                box,
                today=today,
                now_time=now_time,
                completed_since=completed_since,
            )
            total_items = counts.total(section)
            total_pages = -(-total_items // page_size)
            if total_pages:
                page = min(page, total_pages)
                tasks = repos.tasks.list_by_box(
                    actor_id,
                    box,
                    section,
                    today=today,
                    now_time=now_time,
                    completed_since=completed_since,
                    page=page,
                    page_size=page_size,
                )

        person_ids = [shown_person_id(box, task) for task in tasks]
        people = self._people(
            [person_id for person_id in person_ids if person_id is not None],
            with_photos=False,
            with_job_titles=False,
            access_token=None,
            correlation_id=correlation_id,
        )
        return TaskListPageView(
            box=box,
            items=tuple(
                TaskListItemView(
                    task=task,
                    overdue=is_overdue(task, now, self._time_zone),
                    due_group=due_group(task, now, self._time_zone),
                    person=people.get(person_id) if person_id is not None else None,
                )
                for task, person_id in zip(tasks, person_ids, strict=True)
            ),
            counts=counts,
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
