"""Contrato de `createTask` com responsavel (`POST /api/v1/tasks`; T052).

Cenarios 2.2, 2.4, 2.5, 2.6 e 2.8 da historia de usuario 2 e D5. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import pytest
from contract_schema import assert_matches
from sqlalchemy import func, select
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.api.dependencies import get_clock
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"
# 12:00 em America/Sao_Paulo, o fuso padrao de `TASKS_TIME_ZONE`.
NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


@pytest.fixture
def team(tasks_app: TasksTestApp) -> TasksTestApp:
    users = tasks_app.users
    users.put("u-1", property_id="p-1", sector_id="s-1")
    users.put("u-2", property_id="p-1", sector_id="s-2")
    users.put("u-outra", property_id="p-2", sector_id="s-1")
    users.put("u-inativo", status="inactive", property_id="p-1", sector_id="s-1")
    tasks_app.client.app.dependency_overrides[get_clock] = lambda: (lambda: NOW)  # type: ignore[attr-defined]
    return tasks_app


def _create(tasks_app: TasksTestApp, body: dict[str, Any], key: str = "chave-1") -> Any:
    headers = {**full_token("u-1"), "Idempotency-Key": key}
    return tasks_app.client.post(URL, json={"title": "Repor toalhas", **body}, headers=headers)


def _count(tasks_app: TasksTestApp, model: type) -> int:
    with tasks_app.session_factory() as session:
        return session.execute(select(func.count()).select_from(model)).scalar_one()


def test_cenario_2_2_colega_da_mesma_propriedade_recebe_a_tarefa(team: TasksTestApp) -> None:
    response = _create(team, {"assigneeId": "u-2"})

    assert response.status_code == 201
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert data["reminder"] is False
    assert (data["createdById"], data["assigneeId"]) == ("u-1", "u-2")


@pytest.mark.parametrize("assignee", ["u-outra", "u-inativo", "u-inexistente"])
def test_cenario_2_4_responsavel_inelegivel_da_400_igual_nos_tres_casos(
    team: TasksTestApp, assignee: str
) -> None:
    response = _create(team, {"assigneeId": assignee})

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "assigneeId", "reason": "assignee_not_eligible"}
    assert assignee not in response.text
    assert _count(team, TaskModel) == 0


def test_cenario_2_5_responsavel_igual_a_quem_cria_e_lembrete(team: TasksTestApp) -> None:
    response = _create(team, {"assigneeId": "u-1"})

    assert response.status_code == 201
    assert response.json()["data"]["reminder"] is True
    assert team.users.lookups == []


def test_cenario_2_6_sem_responsavel_e_lembrete(team: TasksTestApp) -> None:
    response = _create(team, {})

    assert response.status_code == 201
    assert response.json()["data"]["reminder"] is True
    assert response.json()["data"]["assigneeId"] == "u-1"


@pytest.mark.parametrize(
    ("due", "overdue"),
    [
        ({"dueDate": "2026-12-07"}, True),
        ({"dueDate": "2026-12-08", "dueTime": "11:00"}, True),
        ({"dueDate": "2026-12-08"}, False),
        ({"dueDate": "2026-12-08", "dueTime": "13:00"}, False),
    ],
    ids=["ontem", "hoje-hora-passada", "hoje-sem-hora", "hoje-hora-futura"],
)
def test_cenario_2_8_prazo_no_passado_e_aceito_e_calcula_o_atraso(
    team: TasksTestApp, due: dict[str, str], overdue: bool
) -> None:
    response = _create(team, {"assigneeId": "u-2", **due})

    assert response.status_code == 201
    assert response.json()["data"]["overdue"] is overdue


def test_usuarios_indisponivel_da_503_e_nada_e_gravado(team: TasksTestApp) -> None:
    team.users.down = True

    response = _create(team, {"assigneeId": "u-2"})

    assert response.status_code == 503
    assert_matches(response.json(), "Error")
    assert _count(team, TaskModel) == 0
    assert _count(team, TaskHistoryModel) == 0
    assert team.audit.list_events() == []
