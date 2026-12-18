"""Contrato do alcance da busca (SPEC-039, T018): cenarios 2.5 e 2.8.

2.5: quem nao e gestor e pede `scope = team` recebe HTTP 403 `TASK_TEAM_NOT_MANAGER`, com
`details` vazio (`TeamForbidden`). Ate a SPEC-038 (T020), ninguem e gestor para a busca, e o
resultado e o mesmo para todos. 2.8: nenhum parametro amplia o que a pessoa ve. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
from stored_tasks import freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

pytestmark = requires_postgres

SEARCH = "/api/v1/tasks/search"
ASSIGNEES = "/api/v1/tasks/search/assignees"


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title())


@pytest.mark.parametrize(
    ("url", "params"),
    [
        (SEARCH, {"q": "enxoval", "scope": "team"}),
        (ASSIGNEES, {"scope": "team"}),
    ],
)
def test_cenario_2_5_quem_nao_e_gestor_recebe_403_task_team_not_manager(
    tasks_app: TasksTestApp, url: str, params: dict[str, Any]
) -> None:
    store_one(tasks_app, title="Conferir enxoval")

    response = tasks_app.client.get(url, params=params, headers=full_token("carla"))

    assert_error_example(response, 403, "TeamForbidden")
    assert response.json()["error"]["details"] == {}


@pytest.mark.parametrize(
    "params",
    [
        {"q": "enxoval"},
        {"q": "enxoval", "assigneeId": "bruno"},
        {"q": "enxoval", "status": ["todo", "inProgress", "done", "returned"]},
        {"assigneeId": "bruno"},
        {"q": "enxoval", "pageSize": 100},
    ],
)
def test_cenario_2_8_nenhum_parametro_amplia_o_alcance(
    tasks_app: TasksTestApp, params: dict[str, Any]
) -> None:
    store_one(tasks_app, title="Conferir enxoval")

    response = tasks_app.client.get(SEARCH, params=params, headers=full_token("carla"))

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSearchPage")
    assert response.json()["data"]["items"] == []
    assert response.json()["data"]["pagination"]["totalItems"] == 0


def test_cenario_2_8_a_lista_de_responsaveis_tambem_fica_no_alcance(
    tasks_app: TasksTestApp,
) -> None:
    store_one(tasks_app, title="Conferir enxoval")

    response = tasks_app.client.get(ASSIGNEES, headers=full_token("carla"))

    assert response.status_code == 200, response.text
    assert response.json()["data"]["items"] == []
