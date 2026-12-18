"""Caso de uso `searchTasks`: busca por texto e filtros no que a pessoa ve (SPEC-039, T012;
D3 a D9).

O alcance e uma condicao da propria consulta (D3): o servidor nunca devolve o que `getTask`
nao abriria, e nenhum parametro amplia o que a pessoa ve (SC-002). O dia e a hora locais
saem do mesmo instante, no fuso `TASKS_TIME_ZONE`, para os filtros de prazo e o atraso
concordarem (D5). A contagem vem antes da pagina: ela diz qual e a ultima, e a pagina pedida
alem dela devolve a ultima (contrato, `Page`).

Cada item leva quem criou e o responsavel, com nome e foto, numa chamada a Usuarios por
pagina, fora da transacao; sem Usuarios, os itens saem sem as pessoas, e sem Arquivos, sem a
foto (ADR-015). Nada do texto buscado vai para log nem auditoria (D9).

`scope = team` depende da equipe da SPEC-038 (T020): ate la, e recusado como se quem pede
nao fosse gestor, sem devolver nada (*fail closed*).
"""

from __future__ import annotations

import time as clock
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from tasks_api.application.create_task import utc_now
from tasks_api.application.errors import TeamNotManagerError
from tasks_api.application.ports.repositories import UnitOfWork
from tasks_api.application.ports.search_log import SearchLog, SearchLogEntry
from tasks_api.application.task_people import TaskPeople, TaskPersonView
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, is_overdue
from tasks_api.domain.task_search import (
    LocalNow,
    SearchBox,
    SearchFilters,
    SearchScope,
    search_box,
)


@dataclass(frozen=True, slots=True)
class TaskSearchItemView:
    task: Task
    overdue: bool
    box: SearchBox
    created_by: TaskPersonView | None
    assignee: TaskPersonView | None


@dataclass(frozen=True, slots=True)
class TaskSearchPageView:
    items: tuple[TaskSearchItemView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def local_now(now: datetime, time_zone: str) -> LocalNow:
    """O dia e a hora locais; a hora no minuto, como em `is_overdue`."""

    local = now.astimezone(ZoneInfo(time_zone))
    return LocalNow(today=local.date(), time=local.time().replace(second=0, microsecond=0))


def present_filters(filters: SearchFilters) -> tuple[str, ...]:
    """Os nomes dos filtros presentes, sem os valores, para o log (D9)."""

    present = {
        "q": filters.terms is not None,
        "status": bool(filters.statuses),
        "assigneeId": filters.assignee_id is not None,
        "due": filters.due is not None,
        "dueFrom": filters.due_from is not None,
        "dueTo": filters.due_to is not None,
    }
    return tuple(name for name, used in present.items() if used)


class SearchTasks:
    def __init__(
        self,
        unit_of_work: UnitOfWork,
        people: TaskPeople,
        search_log: SearchLog,
        *,
        time_zone: str,
        now: Callable[[], datetime] = utc_now,
    ) -> None:
        self._unit_of_work = unit_of_work
        self._people = people
        self._log = search_log
        self._time_zone = time_zone
        self._now = now

    def __call__(
        self,
        principal: Principal,
        *,
        scope: SearchScope,
        filters: SearchFilters,
        page: int,
        page_size: int,
        access_token: str | None,
        correlation_id: str | None,
    ) -> TaskSearchPageView:
        actor_id = principal.user_id
        assert actor_id is not None, "get_principal recusa o token sem usuario"
        if scope is SearchScope.TEAM:
            # T020: a equipe vem da SPEC-038. Ate la, ninguem e gestor aqui.
            raise TeamNotManagerError

        started = clock.perf_counter()
        now = self._now()
        today = local_now(now, self._time_zone)
        tasks: list[Task] = []
        with self._unit_of_work() as repos:
            total_items = repos.tasks.count_visible(actor_id, filters, local_now=today)
            total_pages = -(-total_items // page_size)
            if total_pages:
                page = min(page, total_pages)
                tasks = repos.tasks.search_visible(
                    actor_id, filters, local_now=today, page=page, page_size=page_size
                )

        people = self._people(
            [person for task in tasks for person in (task.created_by, task.assignee_id) if person],
            with_photos=True,
            with_job_titles=False,
            access_token=access_token,
            correlation_id=correlation_id,
        )
        view = TaskSearchPageView(
            items=tuple(
                TaskSearchItemView(
                    task=task,
                    overdue=is_overdue(task, now, self._time_zone),
                    box=search_box(task, actor_id, scope),
                    created_by=people.get(task.created_by),
                    assignee=people.get(task.assignee_id or ""),
                )
                for task in tasks
            ),
            page=page,
            page_size=page_size,
            total_items=total_items,
            total_pages=total_pages,
        )
        self._log.record(
            SearchLogEntry(
                operation="searchTasks",
                scope=scope.value,
                filters=present_filters(filters),
                results=total_items,
                latency_ms=round((clock.perf_counter() - started) * 1000),
                correlation_id=correlation_id,
            )
        )
        return view
