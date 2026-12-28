"""Consulta de Minhas tarefas no PostgreSQL (SPEC-036, T025 e T026; D3 e D11).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from stored_tasks import NOW, build_task, freeze_clock, store, store_one
from stubs import FakeManagers, FakeUsers
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.domain.my_tasks import COMPLETED_WINDOW, TaskBox, TaskSection
from tasks_api.domain.task import TaskStatus, due_group, due_sort_key
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

URL = "/api/v1/tasks"
TODAY = date(2026, 12, 8)
ZONE = "America/Sao_Paulo"


@pytest.fixture(autouse=True)
def _clock(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)


def _list(tasks_app: TasksTestApp, user_id: str, box: str, **params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(
        URL, params={"box": box, **params}, headers=full_token(user_id)
    )
    assert response.status_code == 200, response.text
    return response.json()["data"]


def _ids(data: dict[str, Any]) -> list[str]:
    return [item["id"] for item in data["items"]]


def test_cenario_1_2_ordem_dos_grupos_e_dos_prazos(tasks_app: TasksTestApp) -> None:
    # Gravadas fora de ordem, para a ordem vir da consulta.
    expected = {
        "sem prazo, nova": ({"created_at": NOW + timedelta(minutes=1)}, "noDueDate", 8),
        "amanha": ({"due_date": TODAY + timedelta(days=1)}, "upcoming", 6),
        "hoje sem hora": ({"due_date": TODAY}, "today", 5),
        "ontem sem hora": ({"due_date": TODAY - timedelta(days=1)}, "overdue", 2),
        "hoje 18:00": ({"due_date": TODAY, "due_time": time(18)}, "today", 4),
        "sem prazo, antiga": ({}, "noDueDate", 7),
        "hoje 09:00": ({"due_date": TODAY, "due_time": time(9)}, "overdue", 3),
        "ontem 20:00": (
            {"due_date": TODAY - timedelta(days=1), "due_time": time(20)},
            "overdue",
            1,
        ),
        # A que venceu ha mais tempo vem primeiro (DEC-051 q2).
        "semana passada": ({"due_date": TODAY - timedelta(days=7)}, "overdue", 0),
    }
    for title, (changes, _, _) in expected.items():
        store_one(tasks_app, title=title, **changes)

    data = _list(tasks_app, "bruno", "received")

    in_order = sorted(expected.items(), key=lambda entry: entry[1][2])
    assert [(item["title"], item["dueGroup"]) for item in data["items"]] == [
        (title, group) for title, (_, group, _) in in_order
    ]
    assert data["counts"] == {
        "overdue": 4,
        "today": 2,
        "upcoming": 1,
        "noDueDate": 2,
        "completed": 0,
    }


# Meia-noite, o minuto do prazo e o minuto seguinte, no horario local.
@pytest.mark.parametrize("local_time", [time(0, 0), time(14, 0, 59), time(14, 1), time(23, 59)])
def test_a_consulta_agrupa_e_ordena_como_o_dominio(
    tasks_app: TasksTestApp, local_time: time
) -> None:
    now = datetime.combine(TODAY, local_time, tzinfo=ZoneInfo(ZONE)).astimezone(UTC)
    tasks = [
        build_task(due_date=TODAY + timedelta(days=days), due_time=due_time)
        for days in (1, 0, -1)
        for due_time in (None, time(0, 0), time(14, 0), time(23, 59))
    ]
    tasks.append(build_task())
    store(tasks_app.session_factory, *tasks)
    freeze_clock(tasks_app, now)

    data = _list(tasks_app, "bruno", "received")

    groups = ["overdue", "today", "upcoming", "noDueDate"]
    by_domain = sorted(
        tasks, key=lambda t: (groups.index(due_group(t, now, ZONE)), due_sort_key(t))
    )
    assert _ids(data) == [task.id for task in by_domain]
    returned_groups = [item["dueGroup"] for item in data["items"]]
    assert returned_groups == [due_group(task, now, ZONE) for task in by_domain]
    assert {group: data["counts"][group] for group in groups} == {
        group: returned_groups.count(group) for group in groups
    }


def test_120_abertas_em_paginas_de_50_sem_repetir_nem_pular(tasks_app: TasksTestApp) -> None:
    # Quatro prazos e a mesma criacao: dentro de cada um, so o `id` desempata.
    dues = [TODAY - timedelta(days=1), TODAY, TODAY + timedelta(days=1), None]
    tasks = [build_task(due_date=dues[index % 4]) for index in range(120)]
    store(tasks_app.session_factory, *tasks)

    pages = [_list(tasks_app, "bruno", "received", page=page) for page in (1, 2, 3)]

    assert [len(page["items"]) for page in pages] == [50, 50, 20]
    items = [item for page in pages for item in page["items"]]
    assert {item["id"] for item in items} == {task.id for task in tasks}
    assert len(items) == 120
    # As contagens sao do bloco inteiro e iguais a soma das paginas.
    for page in pages:
        assert page["counts"] == {
            "overdue": 30,
            "today": 30,
            "upcoming": 30,
            "noDueDate": 30,
            "completed": 0,
        }
        assert page["pagination"]["totalItems"] == 120
        assert page["pagination"]["totalPages"] == 3
    groups = [item["dueGroup"] for item in items]
    assert groups == ["overdue"] * 30 + ["today"] * 30 + ["upcoming"] * 30 + ["noDueDate"] * 30

    beyond = _list(tasks_app, "bruno", "received", page=2_147_483_647)
    assert beyond == pages[-1]


def test_concluidas_paginadas_da_mais_recente_para_a_mais_antiga(
    tasks_app: TasksTestApp,
) -> None:
    ages = [timedelta(days=3), timedelta(hours=1), COMPLETED_WINDOW, timedelta(days=10)]
    tasks = [
        build_task(assignee_id="ana", status=TaskStatus.DONE, completed_at=NOW - age)
        for age in ages
    ]
    expired = build_task(
        assignee_id="ana",
        status=TaskStatus.DONE,
        completed_at=NOW - COMPLETED_WINDOW - timedelta(microseconds=1),
    )
    store(tasks_app.session_factory, *tasks, expired)

    first = _list(tasks_app, "ana", "reminders", section="completed", pageSize=3)
    second = _list(tasks_app, "ana", "reminders", section="completed", pageSize=3, page=2)

    assert _ids(first) + _ids(second) == [tasks[index].id for index in (1, 0, 3, 2)]
    assert first["counts"]["completed"] == first["pagination"]["totalItems"] == 4


def test_passada_ao_gestor_aparece_para_ele_e_para_quem_criou(tasks_app: TasksTestApp) -> None:
    task = store_one(
        tasks_app,
        assignee_property_id="p-1",
        assignee_sector_id="s-2",
        created_by_property_id="p-1",
        created_by_sector_id="s-1",
    )
    users = FakeUsers()
    users.put("ana", property_id="p-1", sector_id="s-1")
    users.put("bruno", "inactive")
    users.put("gestor", property_id="p-1", sector_id="s-2")
    ReconcileAssignees(
        PostgresUnitOfWork(tasks_app.session_factory),
        InMemoryAuditTrail(),
        users,
        FakeManagers(by_sector={("p-1", "s-2"): "gestor"}),
        now=lambda: NOW,
    ).run_pass(None)

    assert _ids(_list(tasks_app, "gestor", "received")) == [task.id]
    assert _ids(_list(tasks_app, "ana", "sent")) == [task.id]
    assert _ids(_list(tasks_app, "bruno", "received")) == []


def test_lembrete_excluido_nao_aparece_nem_conta(tasks_app: TasksTestApp) -> None:
    deleted = {"deleted_at": NOW, "deletion_reason": "deleted_by_creator", "assignee_id": "ana"}
    store_one(tasks_app, **deleted)
    store_one(tasks_app, status=TaskStatus.DONE, completed_at=NOW, **deleted)

    for section in ("open", "completed"):
        data = _list(tasks_app, "ana", "reminders", section=section)
        assert data["items"] == []
        assert set(data["counts"].values()) == {0}


def test_pagina_do_repositorio_respeita_o_bloco(tasks_app: TasksTestApp) -> None:
    mine = build_task(assignee_id="ana")
    store(tasks_app.session_factory, mine, build_task())

    with tasks_app.session_factory() as session:
        found = PostgresTaskRepository(session).list_by_box(
            "ana",
            TaskBox.REMINDERS,
            TaskSection.OPEN,
            today=TODAY,
            now_time=time(12),
            completed_since=NOW - COMPLETED_WINDOW,
            page=1,
            page_size=50,
        )

    assert found == [mine]
