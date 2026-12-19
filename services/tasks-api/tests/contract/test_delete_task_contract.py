"""Contrato de `deleteTask` (`DELETE /api/v1/tasks/{taskId}`; SPEC-036, T063).

Cenarios 5.1 e 5.3 da historia de usuario 5 e os casos "Concorrencia" e "Permissoes (D2)".
O 5.2, cancelar, e do aplicativo. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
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

URL = "/api/v1/tasks"
REMINDER = {"assignee_id": "ana"}


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title(), property_id="p-1", sector_id="s-1")


def _delete(
    tasks_app: TasksTestApp,
    task_id: str,
    user_id: str = "ana",
    if_match: str | None = '"v1"',
    headers: dict[str, str] | None = None,
) -> Response:
    sent = dict(headers or full_token(user_id))
    if if_match is not None:
        sent["If-Match"] = if_match
    return tasks_app.client.delete(f"{URL}/{task_id}", headers=sent)


def _reminders(tasks_app: TasksTestApp, section: str) -> list[str]:
    response = tasks_app.client.get(
        URL, params={"box": "reminders", "section": section}, headers=full_token("ana")
    )
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskListPage")
    return [item["id"] for item in response.json()["data"]["items"]]


def _assert_unchanged(tasks_app: TasksTestApp, task: Task) -> None:
    assert read(tasks_app, task.id) == task
    assert history_of(tasks_app, task.id) == []


@pytest.mark.parametrize(
    ("section", "changes"),
    [("open", {}), ("completed", {"status": TaskStatus.DONE, "completed_at": NOW})],
)
def test_cenario_5_1_quem_criou_exclui_o_lembrete(
    tasks_app: TasksTestApp, section: str, changes: dict[str, Any]
) -> None:
    task = store_one(tasks_app, **REMINDER, **changes)
    assert _reminders(tasks_app, section) == [task.id]

    response = _delete(tasks_app, task.id)

    assert (response.status_code, response.content) == (204, b"")
    detail = tasks_app.client.get(f"{URL}/{task.id}", headers=full_token("ana"))
    assert_error_example(detail, 404, "TaskNotFound")
    assert _reminders(tasks_app, section) == []


@pytest.mark.parametrize(
    ("user_id", "changes"),
    [("ana", {}), ("bruno", {}), ("ana", RETURNED_BY_BRUNO)],
    ids=["quem-criou", "responsavel", "devolvida"],
)
def test_cenario_5_3_tarefa_atribuida_da_409(
    tasks_app: TasksTestApp, user_id: str, changes: dict[str, Any]
) -> None:
    task = store_one(tasks_app, **changes)

    response = _delete(tasks_app, task.id, user_id)

    assert_error_example(response, 409, "TaskActionNotAllowed")
    _assert_unchanged(tasks_app, task)


def test_versao_antiga_da_412(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **REMINDER, version=2)

    response = _delete(tasks_app, task.id)

    assert_error_example(response, 412, "PreconditionFailed")
    _assert_unchanged(tasks_app, task)


def test_sem_if_match_da_428(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **REMINDER)

    response = _delete(tasks_app, task.id, if_match=None)

    assert_error_example(response, 428, "PreconditionRequired")
    _assert_unchanged(tasks_app, task)


def test_terceiro_recebe_404(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **REMINDER)

    response = _delete(tasks_app, task.id, "carla")

    assert_error_example(response, 404, "TaskNotFound")
    _assert_unchanged(tasks_app, task)


def test_sem_permissao_da_403(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **REMINDER)

    response = _delete(tasks_app, task.id, headers=token("ana", TASKS_CREATE, TASKS_READ))

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_UPDATE}
    _assert_unchanged(tasks_app, task)
