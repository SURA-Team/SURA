"""Atribuir tarefa a alguem da equipe pelo painel, no PostgreSQL (SPEC-038, T029).

Cenarios 3.2 e 3.3 da historia de usuario 3: a tarefa criada entra nos numeros da pessoa e
nos indicadores, e a pessoa de outra propriedade vem com `canAssign` falso e `createTask`
recusa a atribuicao, pela regra da SPEC-035. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from sqlalchemy import func, select
from stored_tasks import freeze_clock
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres
from team_support import MANAGER, members_of, panel, set_up_team

from tasks_api.infrastructure.database.models import TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"
OTHER_HOTEL = "hotel-2"


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)
    tasks_app.managed_units.give(MANAGER, OTHER_HOTEL, "governanca")
    tasks_app.users.put("davi", "active", OTHER_HOTEL, "governanca", name="Davi Prado")


def _create(tasks_app: TasksTestApp, assignee_id: str, key: str) -> int:
    response = tasks_app.client.post(
        URL,
        json={
            "title": "Conferir o enxoval",
            "assigneeId": assignee_id,
            "dueDate": "2026-12-07",
        },
        headers={**full_token(MANAGER), "Idempotency-Key": key},
    )
    return response.status_code


def _count(tasks_app: TasksTestApp) -> int:
    with tasks_app.session_factory() as session:
        return session.execute(select(func.count()).select_from(TaskModel)).scalar_one()


def test_cenario_3_2_a_tarefa_criada_entra_no_painel(tasks_app: TasksTestApp) -> None:
    assert members_of(panel(tasks_app))["ana"] == (0, 0)

    assert _create(tasks_app, "ana", "chave-1") == 201
    data = panel(tasks_app)

    assert members_of(data)["ana"] == (1, 1)
    assert (data["indicators"]["open"], data["indicators"]["overdue"]) == (1, 1)


def test_cenario_3_3_outra_propriedade_nao_pode_receber(
    tasks_app: TasksTestApp,
) -> None:
    members = {member["id"]: member for member in panel(tasks_app)["members"]}

    assert members["davi"]["canAssign"] is False
    assert members["ana"]["canAssign"] is True
    assert _create(tasks_app, "davi", "chave-2") == 400
    assert _count(tasks_app) == 0


def test_gestor_sem_vinculo_ativo_nao_atribui_a_ninguem(
    tasks_app: TasksTestApp,
) -> None:
    tasks_app.users.put(MANAGER, "inactive", "hotel-1", "recepcao", name="Gestor Geral")

    members = panel(tasks_app)["members"]

    assert members
    assert not any(member["canAssign"] for member in members)
