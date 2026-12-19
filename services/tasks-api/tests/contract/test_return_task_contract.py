"""Contrato de `returnTask` (`POST /api/v1/tasks/{taskId}/return`; SPEC-036, T053).

Cenarios 4.1 a 4.5 e 4.7 da historia de usuario 4 e os casos "Concorrencia" e "Permissoes
(D2)". Rodam com `TASKS_TEST_POSTGRES_URL`.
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
REASON = {"reason": "Estou de folga"}


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    for user_id in ("ana", "bruno", "carla"):
        tasks_app.users.put(user_id, name=user_id.title(), property_id="p-1", sector_id="s-1")


def _return(
    tasks_app: TasksTestApp,
    task_id: str,
    body: Any,
    user_id: str = "bruno",
    if_match: str | None = '"v1"',
    headers: dict[str, str] | None = None,
) -> Response:
    sent = dict(headers or full_token(user_id))
    if if_match is not None:
        sent["If-Match"] = if_match
    return tasks_app.client.post(f"{URL}/{task_id}/return", json=body, headers=sent)


def _get(tasks_app: TasksTestApp, task_id: str, user_id: str) -> Response:
    return tasks_app.client.get(f"{URL}/{task_id}", headers=full_token(user_id))


def _box(tasks_app: TasksTestApp, user_id: str, **params: str) -> list[dict[str, Any]]:
    response = tasks_app.client.get(URL, params=params, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskListPage")
    return response.json()["data"]["items"]


def _assign(tasks_app: TasksTestApp, task: Task, assignee_id: str) -> dict[str, Any]:
    response = tasks_app.client.patch(
        f"{URL}/{task.id}",
        json={"assigneeId": assignee_id},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskEnvelope")
    return response.json()["data"]


def _assert_unchanged(tasks_app: TasksTestApp, task: Task) -> None:
    assert read(tasks_app, task.id) == task
    assert history_of(tasks_app, task.id) == []


def test_cenario_4_1_o_responsavel_devolve(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, status=TaskStatus.IN_PROGRESS)

    response = _return(tasks_app, task.id, REASON)

    assert (response.status_code, response.content) == (204, b"")

    [item] = _box(tasks_app, "ana", box="sent")
    assert (item["id"], item["returned"], item["status"]) == (task.id, True, "todo")
    assert "assignee" not in item
    assert item["returnedBy"] == {"id": "bruno", "name": "Bruno"}

    detail = _get(tasks_app, task.id, "ana")
    assert detail.status_code == 200
    assert_matches(detail.json(), "TaskEnvelope")
    assert detail.json()["data"]["returnInfo"] == {
        "returnedById": "bruno",
        "returnedBy": {"id": "bruno", "name": "Bruno"},
        "returnedAt": "2026-12-08T15:00:00Z",
        "reason": "Estou de folga",
    }
    assert detail.headers["ETag"] == '"v2"'

    # Quem devolveu deixa de ver.
    assert_error_example(_get(tasks_app, task.id, "bruno"), 404, "TaskNotFound")
    assert _box(tasks_app, "bruno", box="received") == []


# O cenario 4.2 sao os dois primeiros casos.
@pytest.mark.parametrize(
    ("body", "details"),
    [
        ({"reason": ""}, {"field": "reason", "reason": "required"}),
        ({"reason": "   "}, {"field": "reason", "reason": "required"}),
        ({}, {"field": "reason", "reason": "required"}),
        ({"reason": None}, {"field": "reason", "reason": "invalid_format"}),
        ({"reason": "x" * 501}, {"field": "reason", "reason": "invalid_format"}),
        ({**REASON, "assigneeId": "carla"}, {"field": "assigneeId"}),
    ],
)
def test_cenario_4_2_corpo_invalido_da_400(
    tasks_app: TasksTestApp, body: dict[str, Any], details: dict[str, str]
) -> None:
    task = store_one(tasks_app)

    response = _return(tasks_app, task.id, body)

    assert response.status_code == 400
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == details
    _assert_unchanged(tasks_app, task)


def test_cenario_4_3_outro_colega_tira_a_marca(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **RETURNED_BY_BRUNO)

    data = _assign(tasks_app, task, "carla")

    assert (data["returned"], data["assigneeId"]) == (False, "carla")
    assert "returnInfo" not in data


def test_cenario_4_4_a_si_mesmo_vira_lembrete(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **RETURNED_BY_BRUNO)

    data = _assign(tasks_app, task, "ana")

    assert (data["returned"], data["reminder"]) == (False, True)
    assert [item["id"] for item in _box(tasks_app, "ana", box="reminders")] == [task.id]


def test_cenario_4_5_quem_criou_conclui_e_a_marca_fica(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, **RETURNED_BY_BRUNO)

    response = tasks_app.client.put(
        f"{URL}/{task.id}/status",
        json={"status": "done"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )

    assert response.status_code == 200
    data = response.json()["data"]
    assert (data["status"], data["returned"]) == ("done", True)
    assert data["returnInfo"]["reason"] == "Estou de folga"
    [item] = _box(tasks_app, "ana", box="sent", section="completed")
    assert (item["id"], item["returned"]) == (task.id, True)


@pytest.mark.parametrize(
    ("user_id", "changes"),
    [
        ("ana", {"assignee_id": "ana"}),
        ("bruno", {"status": TaskStatus.DONE, "completed_at": NOW}),
        ("ana", {}),
    ],
    ids=["lembrete", "concluida", "quem-criou"],
)
def test_cenario_4_7_devolucao_que_nao_cabe_da_409(
    tasks_app: TasksTestApp, user_id: str, changes: dict[str, Any]
) -> None:
    task = store_one(tasks_app, **changes)

    response = _return(tasks_app, task.id, REASON, user_id)

    assert_error_example(response, 409, "TaskActionNotAllowed")
    _assert_unchanged(tasks_app, task)


def test_versao_antiga_da_412(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, version=2)

    response = _return(tasks_app, task.id, REASON)

    assert_error_example(response, 412, "PreconditionFailed")
    _assert_unchanged(tasks_app, task)


def test_sem_if_match_da_428(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _return(tasks_app, task.id, REASON, if_match=None)

    assert_error_example(response, 428, "PreconditionRequired")
    _assert_unchanged(tasks_app, task)


def test_terceiro_recebe_404(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _return(tasks_app, task.id, REASON, "carla")

    assert_error_example(response, 404, "TaskNotFound")
    _assert_unchanged(tasks_app, task)


def test_sem_permissao_da_403(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _return(
        tasks_app, task.id, REASON, headers=token("bruno", TASKS_CREATE, TASKS_READ)
    )

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_UPDATE}
    _assert_unchanged(tasks_app, task)
