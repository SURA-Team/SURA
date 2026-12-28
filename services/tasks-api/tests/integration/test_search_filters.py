"""Filtros da busca contra o PostgreSQL: historia 3 da SPEC-039 (T023).

Cenarios 3.1, 3.3, 3.4 e 3.5, com o relogio fixo em 08/12/2026, 12:00 em Sao Paulo
(`stored_tasks.NOW`), e os 400 de `due` com periodo e de `dueTo` antes de `dueFrom`. Rodam
com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import date, time, timedelta
from typing import Any

import pytest
from stored_tasks import NOW, RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.task import TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"
TODAY = date(2026, 12, 8)


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title())


def found(tasks_app: TasksTestApp, **params: Any) -> set[str]:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))
    assert response.status_code == 200, response.text
    return {item["id"] for item in response.json()["data"]["items"]}


def refused(tasks_app: TasksTestApp, **params: Any) -> dict[str, Any]:
    response = tasks_app.client.get(URL, params=params, headers=full_token("ana"))
    assert response.status_code == 400, response.text
    return response.json()["error"]["details"]


def test_cenario_3_1_status_somam_e_devolvida_e_a_sem_responsavel(
    tasks_app: TasksTestApp,
) -> None:
    todo = store_one(tasks_app)
    doing = store_one(tasks_app, status=TaskStatus.IN_PROGRESS)
    done = store_one(tasks_app, status=TaskStatus.DONE, completed_at=NOW)
    returned = store_one(tasks_app, **RETURNED_BY_BRUNO)

    # A devolvida e opcao propria: "A fazer" nao a traz, embora ela fique com status todo.
    assert found(tasks_app, status="todo") == {todo.id}
    assert found(tasks_app, status=["todo", "returned"]) == {todo.id, returned.id}
    assert found(tasks_app, status=["inProgress", "done"]) == {doing.id, done.id}
    assert found(tasks_app, status="returned") == {returned.id}


def test_status_combina_com_o_texto_por_e(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Trocar lâmpada")
    done = store_one(tasks_app, title="Trocar lâmpada", status=TaskStatus.DONE, completed_at=NOW)
    store_one(tasks_app, title="Repor toalhas", status=TaskStatus.DONE, completed_at=NOW)

    assert found(tasks_app, q="lampada", status="done") == {done.id}


def test_filtro_de_responsavel(tasks_app: TasksTestApp) -> None:
    to_bruno = store_one(tasks_app)
    store_one(tasks_app, assignee_id="carla")

    assert found(tasks_app, assigneeId="bruno") == {to_bruno.id}


def test_cenario_3_3_atrasadas_so_as_abertas_com_prazo_vencido(tasks_app: TasksTestApp) -> None:
    yesterday = store_one(tasks_app, due_date=TODAY - timedelta(days=1))
    this_morning = store_one(tasks_app, due_date=TODAY, due_time=time(11, 59))
    store_one(tasks_app, due_date=TODAY, due_time=time(12, 0))
    store_one(tasks_app, due_date=TODAY)
    store_one(
        tasks_app,
        due_date=TODAY - timedelta(days=5),
        status=TaskStatus.DONE,
        completed_at=NOW,
    )
    store_one(tasks_app)

    assert found(tasks_app, due="overdue") == {yesterday.id, this_morning.id}


def test_cenario_3_4_hoje_proximos_7_dias_e_sem_prazo(tasks_app: TasksTestApp) -> None:
    yesterday = store_one(tasks_app, due_date=TODAY - timedelta(days=1))
    today = store_one(tasks_app, due_date=TODAY, due_time=time(8, 0))
    seventh = store_one(tasks_app, due_date=TODAY + timedelta(days=7))
    eighth = store_one(tasks_app, due_date=TODAY + timedelta(days=8))
    no_due = store_one(tasks_app)

    assert found(tasks_app, due="today") == {today.id}
    assert found(tasks_app, due="next7Days") == {today.id, seventh.id}
    assert found(tasks_app, due="noDueDate") == {no_due.id}
    assert yesterday.id not in found(tasks_app, due="next7Days")
    assert eighth.id not in found(tasks_app, due="next7Days")


def test_hoje_segue_o_fuso_de_referencia(tasks_app: TasksTestApp) -> None:
    # 01:00 UTC de 09/12 ainda e 08/12 em Sao Paulo.
    freeze_clock(tasks_app, NOW.replace(day=9, hour=1))
    today = store_one(tasks_app, due_date=TODAY)
    store_one(tasks_app, due_date=TODAY + timedelta(days=1))

    assert found(tasks_app, due="today") == {today.id}


def test_cenario_3_5_periodo_de_datas_inclusivo(tasks_app: TasksTestApp) -> None:
    first = store_one(tasks_app, due_date=date(2026, 12, 10))
    last = store_one(tasks_app, due_date=date(2026, 12, 12))
    after = store_one(tasks_app, due_date=date(2026, 12, 13))
    store_one(tasks_app)

    assert found(tasks_app, dueFrom="2026-12-10", dueTo="2026-12-12") == {first.id, last.id}
    # So um dos lados: o periodo fica aberto do outro, e a tarefa sem prazo nunca entra.
    assert found(tasks_app, dueFrom="2026-12-12") == {last.id, after.id}
    assert found(tasks_app, dueTo="2026-12-10") == {first.id}


def test_cenario_3_5_due_com_periodo_e_periodo_invertido_sao_recusados(
    tasks_app: TasksTestApp,
) -> None:
    assert refused(tasks_app, due="today", dueFrom="2026-12-10") == {
        "field": "due",
        "reason": "invalid_format",
    }
    assert refused(tasks_app, dueFrom="2026-12-12", dueTo="2026-12-10") == {
        "field": "dueTo",
        "reason": "invalid_format",
    }


def test_filtros_diferentes_combinam_por_e(tasks_app: TasksTestApp) -> None:
    match = store_one(tasks_app, due_date=TODAY - timedelta(days=2))
    store_one(tasks_app, due_date=TODAY - timedelta(days=2), assignee_id="carla")
    store_one(tasks_app)

    assert found(tasks_app, assigneeId="bruno", due="overdue") == {match.id}
