"""A busca do gestor nas tarefas da equipe, contra o PostgreSQL (SPEC-039, T017).

Cenarios 2.3 e 2.4 (parte `team`), os lembretes da equipe, que nunca entram (2.2), o que a
busca devolve e `getTask` abre (SC-002), quem sai da equipe e a dependencia fora do ar (503,
*fail closed*). A equipe e a de `team_support`. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
from stored_tasks import RETURNED_BY_BRUNO, freeze_clock, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres
from team_support import HOTEL, KITCHEN, MANAGER, set_up_team

pytestmark = requires_postgres

URL = "/api/v1/tasks/search"
ASSIGNEES = "/api/v1/tasks/search/assignees"
TEAM = {"scope": "team"}


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)


def _get(tasks_app: TasksTestApp, url: str, user_id: str = MANAGER, **params: Any):
    return tasks_app.client.get(url, params=params, headers=full_token(user_id))


def _items(tasks_app: TasksTestApp, **params: Any) -> dict[str, dict[str, Any]]:
    response = _get(tasks_app, URL, **params)
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskSearchPage")
    return {item["id"]: item for item in response.json()["data"]["items"]}


def test_cenario_2_4_equipe_traz_so_o_atribuido_as_pessoas_dela(tasks_app: TasksTestApp) -> None:
    from_outside = store_one(tasks_app, title="Vistoria 1", created_by="zeca", assignee_id="ana")
    inside = store_one(tasks_app, title="Vistoria 2", created_by="ana", assignee_id="bia")
    by_manager = store_one(tasks_app, title="Vistoria 3", created_by=MANAGER, assignee_id="carla")
    # Fora do alcance: do gestor, de quem nao e da equipe, o que a equipe mandou para fora, a
    # devolvida e os lembretes.
    mine = store_one(tasks_app, title="Vistoria 4", created_by="ana", assignee_id=MANAGER)
    store_one(tasks_app, title="Vistoria 5", created_by="ana", assignee_id="zeca")
    store_one(tasks_app, title="Vistoria 6", **RETURNED_BY_BRUNO)
    reminder = store_one(tasks_app, title="Vistoria 7", created_by=MANAGER, assignee_id=MANAGER)
    store_one(tasks_app, title="Vistoria 8", created_by="ana", assignee_id="ana")

    team = _items(tasks_app, q="vistoria", **TEAM)
    assert set(team) == {from_outside.id, inside.id, by_manager.id}
    assert {item["box"] for item in team.values()} == {"team"}
    assert team[by_manager.id]["createdBy"]["id"] == MANAGER
    assert team[from_outside.id]["assignee"]["name"] == "Ana Souza"

    # "Minhas" continua so com o que o gestor criou ou recebeu.
    assert set(_items(tasks_app, q="vistoria")) == {mine.id, reminder.id, by_manager.id}


def test_cenario_2_2_lembrete_da_equipe_nunca_aparece(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, title="Ligar para o médico", created_by="ana", assignee_id="ana")

    assert _items(tasks_app, q="medico", **TEAM) == {}
    assert _items(tasks_app, assigneeId="ana", **TEAM) == {}


def test_cenario_2_3_o_gestor_abre_o_que_achou_e_so_altera_o_que_criou(
    tasks_app: TasksTestApp,
) -> None:
    others = store_one(tasks_app, title="Auditoria A", created_by="zeca", assignee_id="ana")
    own = store_one(tasks_app, title="Auditoria B", created_by=MANAGER, assignee_id="ana")

    found = _items(tasks_app, q="auditoria", **TEAM)

    assert set(found) == {others.id, own.id}
    for task_id in found:
        response = _get(tasks_app, f"/api/v1/tasks/{task_id}")
        assert response.status_code == 200, response.text
    statuses = {
        task.id: tasks_app.client.patch(
            f"/api/v1/tasks/{task.id}",
            json={"title": "Auditoria nova"},
            headers={**full_token(MANAGER), "If-Match": '"v1"'},
        ).status_code
        for task in (others, own)
    }
    assert statuses == {others.id: 409, own.id: 200}


def test_os_filtros_se_combinam_com_a_equipe(tasks_app: TasksTestApp) -> None:
    ana = store_one(tasks_app, title="Trocar cortina", created_by="zeca", assignee_id="ana")
    store_one(tasks_app, title="Trocar cortina", created_by="zeca", assignee_id="bia")

    assert set(_items(tasks_app, q="cortina", assigneeId="ana", **TEAM)) == {ana.id}
    # De fora da equipe: o filtro nao amplia o alcance.
    store_one(tasks_app, title="Trocar cortina", created_by="ana", assignee_id="zeca")
    assert _items(tasks_app, assigneeId="zeca", **TEAM) == {}


def test_responsaveis_da_equipe_sao_os_das_tarefas_dela(tasks_app: TasksTestApp) -> None:
    store_one(tasks_app, created_by="zeca", assignee_id="bia")
    store_one(tasks_app, created_by="zeca", assignee_id="ana")
    store_one(tasks_app, created_by="carla", assignee_id="carla")
    store_one(tasks_app, created_by=MANAGER, assignee_id="zeca")

    response = _get(tasks_app, ASSIGNEES, **TEAM)

    assert response.status_code == 200, response.text
    assert_matches(response.json(), "AssigneeOptionPage")
    names = [item["name"] for item in response.json()["data"]["items"]]
    assert names == ["Ana Souza", "Bia Lima"]


def test_quem_sai_da_equipe_sai_da_busca_no_pedido_seguinte(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, title="Repor frigobar", created_by="zeca", assignee_id="ana")
    assert set(_items(tasks_app, q="frigobar", **TEAM)) == {task.id}

    tasks_app.users.put("ana", "active", HOTEL, KITCHEN, name="Ana Souza")

    assert _items(tasks_app, q="frigobar", **TEAM) == {}


def test_gestor_de_unidade_sem_ninguem_nao_encontra_nada(tasks_app: TasksTestApp) -> None:
    tasks_app.managed_units.give("rita", "hotel-9", "recepcao")
    store_one(tasks_app, title="Repor frigobar", created_by="zeca", assignee_id="ana")

    response = _get(tasks_app, URL, "rita", q="frigobar", **TEAM)

    assert response.status_code == 200, response.text
    assert response.json()["data"]["items"] == []


@pytest.mark.parametrize("down", ["managed_units", "users"])
@pytest.mark.parametrize(("url", "params"), [(URL, {"q": "cortina"}), (ASSIGNEES, {})])
def test_dependencia_fora_do_ar_recusa_a_busca_da_equipe(
    tasks_app: TasksTestApp, down: str, url: str, params: dict[str, str]
) -> None:
    store_one(tasks_app, title="Trocar cortina", created_by="zeca", assignee_id="ana")
    getattr(tasks_app, down).down = True

    assert_error_example(_get(tasks_app, url, **params, **TEAM), 503, "ServiceUnavailable")


def test_minhas_nao_depende_da_equipe(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, title="Trocar cortina", created_by=MANAGER, assignee_id="ana")
    tasks_app.managed_units.down = True

    assert set(_items(tasks_app, q="cortina", scope="mine")) == {task.id}
    assert tasks_app.managed_units.calls == []
