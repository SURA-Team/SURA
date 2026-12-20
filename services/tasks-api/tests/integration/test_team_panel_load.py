"""Carga do Painel da equipe no PostgreSQL (SPEC-038, T014; SC-001).

Com 50 pessoas na equipe e 2.000 tarefas abertas atribuidas a elas, mais 500 concluidas nos
ultimos 30 dias, o painel responde em ate 3 segundos. O tempo e o do pedido inteiro, com os
dubles das outras dependencias. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import time as clock
from datetime import date, timedelta

from stored_tasks import NOW, build_task, freeze_clock, store
from tasks_app import TasksTestApp
from tasks_database import requires_postgres
from team_support import HOTEL, MANAGER, RECEPTION, panel

from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

PEOPLE = 50
OPEN_TASKS = 2_000
DONE_TASKS = 500
LIMIT_SECONDS = 3.0


def test_sc_001_painel_com_50_pessoas_e_2000_abertas_em_ate_3_segundos(
    tasks_app: TasksTestApp,
) -> None:
    freeze_clock(tasks_app)
    tasks_app.managed_units.give(MANAGER, HOTEL, RECEPTION)
    tasks_app.users.put(MANAGER, "active", HOTEL, RECEPTION, name="Gestor Geral")
    people = [f"pessoa-{index:02d}" for index in range(PEOPLE)]
    for person in people:
        tasks_app.users.put(person, "active", HOTEL, RECEPTION, name=f"Pessoa {person}")

    today = date(2026, 12, 8)
    open_tasks = [
        build_task(
            created_by="rita",
            assignee_id=people[index % PEOPLE],
            due_date=today + timedelta(days=index % 7 - 3),
        )
        for index in range(OPEN_TASKS)
    ]
    done_tasks = [
        build_task(
            created_by="rita",
            assignee_id=people[index % PEOPLE],
            status=TaskStatus.DONE,
            completed_at=NOW - timedelta(days=index % 29),
            due_date=today - timedelta(days=index % 20),
        )
        for index in range(DONE_TASKS)
    ]
    store(tasks_app.session_factory, *open_tasks, *done_tasks)
    panel(tasks_app)  # aquece a conexao e o plano

    started = clock.perf_counter()
    data = panel(tasks_app)
    elapsed = clock.perf_counter() - started

    assert len(data["members"]) == PEOPLE
    assert data["indicators"]["open"] == OPEN_TASKS
    assert data["indicators"]["completedLast30Days"] == DONE_TASKS
    assert elapsed <= LIMIT_SECONDS, f"{elapsed:.2f} s"
