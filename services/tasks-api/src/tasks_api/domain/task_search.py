"""Regras puras da busca de tarefas (SPEC-039, D3, D5 e D8).

O alcance, os filtros e o bloco do resultado, com os valores do contrato. A consulta que
os aplica fica no repositorio; o dia e a hora locais vem de quem chama, no fuso
`TASKS_TIME_ZONE`, como em Minhas tarefas (SPEC-036, D11).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta
from enum import StrEnum

from tasks_api.domain.task import Task, is_reminder

# `next7Days`: de hoje ate 7 dias depois, os dois inclusive (D5).
NEXT_DAYS = 7


class SearchScope(StrEnum):
    """Alcance da busca (D3): `mine` e o padrao; `team`, so para o gestor (SPEC-038)."""

    MINE = "mine"
    TEAM = "team"


class SearchStatus(StrEnum):
    """`TaskSearchStatus` do contrato: os tres status e a devolvida (SPEC-036, D5)."""

    TODO = "todo"
    IN_PROGRESS = "inProgress"
    DONE = "done"
    RETURNED = "returned"


class SearchDue(StrEnum):
    """`TaskSearchDue` do contrato: as opcoes rapidas do prazo (FR-006)."""

    OVERDUE = "overdue"
    TODAY = "today"
    NEXT_7_DAYS = "next7Days"
    NO_DUE_DATE = "noDueDate"


class SearchBox(StrEnum):
    """`TaskSearchBox` do contrato: o bloco do resultado (D8)."""

    REMINDERS = "reminders"
    RECEIVED = "received"
    SENT = "sent"
    TEAM = "team"


@dataclass(frozen=True, slots=True)
class SearchFilters:
    """Os filtros da busca, ja validados. Os diferentes se combinam por "e" (D5).

    `statuses` soma os valores (ou). `due` e o periodo (`due_from`, `due_to`) nao vem
    juntos: a API recusa antes.
    """

    terms: tuple[str, ...] | None = None
    statuses: frozenset[SearchStatus] = frozenset()
    assignee_id: str | None = None
    due: SearchDue | None = None
    due_from: date | None = None
    due_to: date | None = None


@dataclass(frozen=True, slots=True)
class LocalNow:
    """O dia e a hora locais da busca, com a hora no minuto (como `is_overdue`)."""

    today: date
    time: time

    @property
    def last_upcoming_day(self) -> date:
        return self.today + timedelta(days=NEXT_DAYS)


def search_box(task: Task, actor_id: str, scope: SearchScope) -> SearchBox:
    """O bloco do resultado para quem busca (D8).

    Em `team`, sempre `team`. Em `mine`: lembrete, recebida (outra pessoa criou) ou enviada
    (quem busca criou, e o responsavel e outra pessoa ou ninguem, na devolvida).
    """

    if scope is SearchScope.TEAM:
        return SearchBox.TEAM
    if is_reminder(task.created_by, task.assignee_id):
        return SearchBox.REMINDERS
    if task.assignee_id == actor_id:
        return SearchBox.RECEIVED
    return SearchBox.SENT
