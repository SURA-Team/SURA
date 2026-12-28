"""Tarefas de uma pessoa da equipe e leitura pelo gestor no PostgreSQL (SPEC-038, T022).

Cenarios 2.1 a 2.5 da historia de usuario 2 e FR-006: a lista da pessoa, o detalhe so para
leitura, a recusa das alteracoes de quem nao criou (HTTP 409), as acoes de quem criou, a
saida da equipe e Estrutura ou Usuarios fora do ar (HTTP 503). Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from datetime import date, time, timedelta
from typing import Any

import pytest
from stored_tasks import NOW, freeze_clock, read, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres
from team_support import HOTEL, KITCHEN, MANAGER, member_tasks_url, set_up_team

from tasks_api.domain.audit import AuditAction
from tasks_api.domain.task import Task, TaskStatus

pytestmark = requires_postgres

URL = "/api/v1/tasks"
TODAY = date(2026, 12, 8)
YESTERDAY = TODAY - timedelta(days=1)


@pytest.fixture(autouse=True)
def _team(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    set_up_team(tasks_app)


def _give(tasks_app: TasksTestApp, assignee_id: str = "ana", **changes: Any) -> Task:
    """Tarefa atribuida por Zeca, que nao e da equipe, salvo outro `created_by`."""

    return store_one(
        tasks_app, **{"created_by": "zeca", "assignee_id": assignee_id, **changes}
    )


def _list(tasks_app: TasksTestApp, user_id: str = "ana", **params: Any) -> Any:
    return tasks_app.client.get(
        member_tasks_url(user_id), params=params, headers=full_token(MANAGER)
    )


def _detail(tasks_app: TasksTestApp, task_id: str, user_id: str = MANAGER) -> Any:
    return tasks_app.client.get(f"{URL}/{task_id}", headers=full_token(user_id))


def _denied_events(tasks_app: TasksTestApp) -> list[tuple[str | None, str | None]]:
    return [
        (event.user_id, event.resource_id)
        for event in tasks_app.audit.list_events()
        if event.action is AuditAction.TASK_ACCESS_DENIED
    ]


def test_cenario_2_1_tarefas_da_pessoa_por_prazo_sem_lembretes(
    tasks_app: TasksTestApp,
) -> None:
    overdue = _give(tasks_app, due_date=YESTERDAY)
    today = _give(tasks_app, due_date=TODAY, due_time=time(18))
    no_due = _give(tasks_app)
    _give(tasks_app, created_by="ana")  # lembrete de Ana
    _give(tasks_app, "bia")  # de outra pessoa
    done = _give(
        tasks_app, status=TaskStatus.DONE, completed_at=NOW - timedelta(days=1)
    )

    response = _list(tasks_app)
    completed = _list(tasks_app, section="completed")

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert [item["id"] for item in data["items"]] == [overdue.id, today.id, no_due.id]
    assert [item["dueGroup"] for item in data["items"]] == [
        "overdue",
        "today",
        "noDueDate",
    ]
    assert data["counts"] == {
        "overdue": 1,
        "today": 1,
        "upcoming": 0,
        "noDueDate": 1,
        "completed": 1,
    }
    assert data["items"][0]["createdBy"]["name"] == "Zeca Rocha"
    assert [item["id"] for item in completed.json()["data"]["items"]] == [done.id]


def test_cenario_2_1_pessoa_sem_tarefas_abertas(tasks_app: TasksTestApp) -> None:
    data = _list(tasks_app, "carla").json()["data"]

    assert data["items"] == []
    assert data["pagination"]["totalItems"] == 0


def test_cenario_2_2_gestor_abre_o_detalhe(tasks_app: TasksTestApp) -> None:
    task = _give(tasks_app, due_date=TODAY)

    response = _detail(tasks_app, task.id)

    assert response.status_code == 200, response.text
    data = response.json()["data"]
    assert (data["id"], data["createdBy"]["id"], data["dueDate"]) == (
        task.id,
        "zeca",
        "2026-12-08",
    )


@pytest.mark.parametrize(
    ("method", "suffix", "body"),
    [
        ("patch", "", {"title": "Outro título"}),
        ("put", "/status", {"status": "done"}),
        ("post", "/return", {"reason": "Não é da equipe"}),
    ],
)
def test_cenario_2_3_gestor_nao_altera_tarefa_que_nao_criou(
    tasks_app: TasksTestApp, method: str, suffix: str, body: dict[str, str]
) -> None:
    task = _give(tasks_app)

    response = getattr(tasks_app.client, method)(
        f"{URL}/{task.id}{suffix}",
        json=body,
        headers={**full_token(MANAGER), "If-Match": '"v1"'},
    )

    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "TASK_ACTION_NOT_ALLOWED"
    assert read(tasks_app, task.id) == task


def test_cenario_2_3_gestor_nao_exclui_tarefa_que_nao_criou(
    tasks_app: TasksTestApp,
) -> None:
    task = _give(tasks_app)

    response = tasks_app.client.delete(
        f"{URL}/{task.id}", headers={**full_token(MANAGER), "If-Match": '"v1"'}
    )

    assert response.status_code == 409, response.text
    assert read(tasks_app, task.id).deleted_at is None


def test_cenario_2_4_tarefa_que_o_gestor_criou_tem_as_acoes_de_quem_criou(
    tasks_app: TasksTestApp,
) -> None:
    task = _give(tasks_app, created_by=MANAGER)

    response = tasks_app.client.patch(
        f"{URL}/{task.id}",
        json={"title": "Repor lençóis"},
        headers={**full_token(MANAGER), "If-Match": '"v1"'},
    )

    assert response.status_code == 200, response.text
    assert read(tasks_app, task.id).title == "Repor lençóis"


def test_cenario_2_5_quem_saiu_da_equipe_nao_e_mais_lido(
    tasks_app: TasksTestApp,
) -> None:
    task = _give(tasks_app)
    tasks_app.users.put("ana", "active", HOTEL, KITCHEN, name="Ana Souza")

    listing = _list(tasks_app)
    detail = _detail(tasks_app, task.id)

    assert (listing.status_code, listing.json()["error"]["code"]) == (
        404,
        "TASK_NOT_FOUND",
    )
    assert (detail.status_code, detail.json()["error"]["code"]) == (
        404,
        "TASK_NOT_FOUND",
    )
    assert _denied_events(tasks_app) == [(MANAGER, task.id)]


def test_fr_006_pessoa_de_fora_ou_inexistente_da_o_mesmo_404(
    tasks_app: TasksTestApp,
) -> None:
    outside = _list(tasks_app, "zeca")
    missing = _list(tasks_app, "ninguem")

    assert outside.status_code == missing.status_code == 404
    assert outside.json() == missing.json()


def test_fr_006_gestor_nao_le_o_lembrete_nem_a_tarefa_de_fora(
    tasks_app: TasksTestApp,
) -> None:
    reminder = _give(tasks_app, created_by="ana")
    outside = _give(tasks_app, "zeca", created_by="rita")

    assert _detail(tasks_app, reminder.id).status_code == 404
    assert _detail(tasks_app, outside.id).status_code == 404
    assert _denied_events(tasks_app) == [(MANAGER, reminder.id), (MANAGER, outside.id)]


def test_quem_nao_e_gestor_recebe_403(tasks_app: TasksTestApp) -> None:
    response = tasks_app.client.get(member_tasks_url("bia"), headers=full_token("ana"))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "TASK_TEAM_NOT_MANAGER"


@pytest.mark.parametrize("down", ["managed_units", "users"])
def test_estrutura_ou_usuarios_fora_do_ar_da_503(
    tasks_app: TasksTestApp, down: str
) -> None:
    task = _give(tasks_app)
    getattr(tasks_app, down).down = True

    listing = _list(tasks_app)
    detail = _detail(tasks_app, task.id)

    assert listing.status_code == 503
    assert detail.status_code == 503
    # A recusa por falha de dependencia tambem vai para a auditoria (data-model.md, ADR-008).
    assert _denied_events(tasks_app) == [(MANAGER, task.id)]


def test_criador_e_responsavel_continuam_lendo_sem_consultar_a_equipe(
    tasks_app: TasksTestApp,
) -> None:
    task = _give(tasks_app)
    tasks_app.managed_units.down = True

    assert _detail(tasks_app, task.id, "zeca").status_code == 200
    assert _detail(tasks_app, task.id, "ana").status_code == 200
    assert tasks_app.managed_units.calls == []
