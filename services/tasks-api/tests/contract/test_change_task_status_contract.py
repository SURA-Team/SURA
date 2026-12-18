"""Contrato de `changeTaskStatus` (`PUT /api/v1/tasks/{taskId}/status`; SPEC-036, T034).

Cenarios 2.1 a 2.5 da historia de usuario 2 e os casos "Concorrencia" e "Toque duplo".
Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_matches, contract_example
from httpx import Response
from stored_tasks import (
    NOW,
    RETURNED_BY_BRUNO,
    freeze_clock,
    history_of,
    read,
    store_one,
)
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_READ, TASKS_UPDATE
from tasks_api.domain.task import Task, TaskStatus

pytestmark = requires_postgres

DONE = {"status": TaskStatus.DONE, "completed_at": NOW}


@pytest.fixture(autouse=True)
def _clock(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)


def _put(
    tasks_app: TasksTestApp,
    task_id: str,
    user_id: str,
    body: Any,
    if_match: str | None = '"v1"',
    headers: dict[str, str] | None = None,
) -> Response:
    sent = dict(headers or full_token(user_id))
    if if_match is not None:
        sent["If-Match"] = if_match
    return tasks_app.client.put(f"/api/v1/tasks/{task_id}/status", json=body, headers=sent)


def _assert_error(response: Response, status_code: int, name: str) -> None:
    assert response.status_code == status_code, response.text
    assert_matches(response.json(), "Error")
    # O envelope comum manda `details` vazio, que o exemplo do contrato omite.
    error, example = response.json()["error"], contract_example(name)["error"]
    assert (error["code"], error["message"]) == (example["code"], example["message"])


def _assert_unchanged(tasks_app: TasksTestApp, task: Task) -> None:
    assert read(tasks_app, task.id) == task
    assert history_of(tasks_app, task.id) == []


# 2.1, o responsavel; 2.2, quem criou.
@pytest.mark.parametrize("user_id", ["bruno", "ana"])
def test_cenarios_2_1_e_2_2_concluir(tasks_app: TasksTestApp, user_id: str) -> None:
    task = store_one(tasks_app)

    response = _put(tasks_app, task.id, user_id, {"status": "done"})

    assert response.status_code == 200
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert (data["status"], data["completedAt"]) == ("done", "2026-12-08T15:00:00Z")
    assert data["version"] == 2
    assert response.headers["ETag"] == '"v2"'
    # A resposta sai sem as pessoas, e Usuarios nem e consultado (D18).
    assert "createdBy" not in data and "assignee" not in data
    assert tasks_app.users.lookups == []


def test_cenario_2_3_o_responsavel_muda_o_andamento(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    started = _put(tasks_app, task.id, "bruno", {"status": "inProgress"})
    back = _put(tasks_app, task.id, "bruno", {"status": "todo"}, started.headers["ETag"])

    assert (started.status_code, started.json()["data"]["status"]) == (200, "inProgress")
    assert (back.status_code, back.json()["data"]["status"]) == (200, "todo")
    assert back.headers["ETag"] == '"v3"'


def test_cenario_2_3_quem_criou_nao_muda_o_andamento(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _put(tasks_app, task.id, "ana", {"status": "inProgress"})

    _assert_error(response, 409, "TaskActionNotAllowed")
    _assert_unchanged(tasks_app, task)


@pytest.mark.parametrize("user_id", ["bruno", "ana"])
def test_cenario_2_4_reabrir_limpa_a_conclusao(tasks_app: TasksTestApp, user_id: str) -> None:
    task = store_one(tasks_app, **DONE)

    response = _put(tasks_app, task.id, user_id, {"status": "todo"})

    assert response.status_code == 200
    assert_matches(response.json(), "TaskEnvelope")
    assert response.json()["data"]["status"] == "todo"
    assert "completedAt" not in response.json()["data"]


def test_cenario_2_4_concluida_nao_vai_para_em_andamento(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **DONE)

    response = _put(tasks_app, task.id, "bruno", {"status": "inProgress"})

    _assert_error(response, 409, "TaskActionNotAllowed")
    _assert_unchanged(tasks_app, task)


def test_cenario_2_5_terceiro_recebe_404(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)
    returned = store_one(tasks_app, **RETURNED_BY_BRUNO)

    _assert_error(
        _put(tasks_app, task.id, "carla", {"status": "done"}), 404, "TaskNotFound"
    )
    # Quem devolveu tambem deixou de ver.
    _assert_error(
        _put(tasks_app, returned.id, "bruno", {"status": "done"}), 404, "TaskNotFound"
    )
    _assert_unchanged(tasks_app, task)
    _assert_unchanged(tasks_app, returned)


def test_cenario_2_5_sem_permissao_da_403(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _put(
        tasks_app,
        task.id,
        "bruno",
        {"status": "done"},
        headers=token("bruno", TASKS_CREATE, TASKS_READ),
    )

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_UPDATE}
    _assert_unchanged(tasks_app, task)


# O `If-Match` fora do formato e uma versao que nenhuma tarefa tem.
@pytest.mark.parametrize("if_match", ['"v1"', "qualquer"])
def test_versao_antiga_da_412(tasks_app: TasksTestApp, if_match: str) -> None:
    task = store_one(tasks_app, status=TaskStatus.IN_PROGRESS, version=2)

    response = _put(tasks_app, task.id, "ana", {"status": "done"}, if_match)

    _assert_error(response, 412, "PreconditionFailed")
    _assert_unchanged(tasks_app, task)


def test_sem_if_match_da_428(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _put(tasks_app, task.id, "bruno", {"status": "done"}, None)

    _assert_error(response, 428, "PreconditionRequired")
    _assert_unchanged(tasks_app, task)


def test_toque_duplo_devolve_200_sem_nova_versao(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    first = _put(tasks_app, task.id, "bruno", {"status": "done"})
    second = _put(tasks_app, task.id, "bruno", {"status": "done"})

    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert second.headers["ETag"] == '"v2"'
    assert len(history_of(tasks_app, task.id)) == 1


@pytest.mark.parametrize(
    ("body", "details"),
    [
        ({}, {"field": "status", "reason": "required"}),
        ({"status": "paused"}, {"field": "status", "reason": "invalid_format"}),
        ({"status": None}, {"field": "status", "reason": "invalid_format"}),
        ({"status": "done", "title": "Outro"}, {"field": "title"}),
    ],
)
def test_corpo_invalido_da_400(
    tasks_app: TasksTestApp, body: dict[str, Any], details: dict[str, str]
) -> None:
    task = store_one(tasks_app)

    response = _put(tasks_app, task.id, "bruno", body)

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == details
    _assert_unchanged(tasks_app, task)
