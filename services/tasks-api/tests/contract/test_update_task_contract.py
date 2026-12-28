"""Contrato de `updateTask` (`PATCH /api/v1/tasks/{taskId}`; SPEC-036, T044).

Cenarios 3.2 a 3.8 da historia de usuario 3 e os casos "Concorrencia" e "Permissoes (D2)".
Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from typing import Any

import pytest
from contract_schema import assert_error_example, assert_matches
from httpx import Response
from stored_tasks import freeze_clock, history_of, read, store_one
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_READ, TASKS_UPDATE
from tasks_api.domain.task import Task

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture(autouse=True)
def _clock_and_people(tasks_app: TasksTestApp) -> None:
    freeze_clock(tasks_app)
    users = tasks_app.users
    users.put("ana", property_id="p-1", sector_id="s-recepcao")
    users.put("bruno", property_id="p-1", sector_id="s-governanca")
    users.put("carla", property_id="p-1", sector_id="s-cozinha")
    users.put("de-fora", property_id="p-2", sector_id="s-recepcao")
    users.put("inativo", "inactive", property_id="p-1")


def _patch(
    tasks_app: TasksTestApp,
    task_id: str,
    body: Any,
    user_id: str = "ana",
    if_match: str | None = '"v1"',
    headers: dict[str, str] | None = None,
) -> Response:
    sent = dict(headers or full_token(user_id))
    if if_match is not None:
        sent["If-Match"] = if_match
    return tasks_app.client.patch(f"{URL}/{task_id}", json=body, headers=sent)


def _ok(response: Response) -> dict[str, Any]:
    assert response.status_code == 200, response.text
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert response.headers["ETag"] == f'"v{data["version"]}"'
    return data


def _assert_invalid(response: Response, details: dict[str, str]) -> None:
    assert response.status_code == 400, response.text
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == details


def _assert_unchanged(tasks_app: TasksTestApp, task: Task) -> None:
    assert read(tasks_app, task.id) == task
    assert history_of(tasks_app, task.id) == []


def _box(tasks_app: TasksTestApp, user_id: str, box: str) -> list[dict[str, Any]]:
    response = tasks_app.client.get(URL, params={"box": box}, headers=full_token(user_id))
    assert response.status_code == 200, response.text
    return response.json()["data"]["items"]


def test_cenario_3_2_quem_criou_edita(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _patch(
        tasks_app,
        task.id,
        {
            "title": " Repor lençóis ",
            "description": "Andar 3",
            "dueDate": "2026-12-10",
            "dueTime": "14:30",
        },
    )

    data = _ok(response)
    assert (data["title"], data["description"]) == ("Repor lençóis", "Andar 3")
    assert (data["dueDate"], data["dueTime"], data["version"]) == ("2026-12-10", "14:30", 2)
    assert data["assigneeId"] == "bruno"
    # A resposta sai sem as pessoas, e Usuarios nem e consultado (D18).
    assert "createdBy" not in data and "assignee" not in data
    assert tasks_app.users.lookups == []


def test_cenario_3_2_null_limpa_os_campos(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)
    filled = _patch(
        tasks_app,
        task.id,
        {"description": "Andar 3", "dueDate": "2026-12-10", "dueTime": "14:30"},
    )

    data = _ok(
        _patch(
            tasks_app,
            task.id,
            {"description": None, "dueDate": None},
            if_match=filled.headers["ETag"],
        )
    )

    assert not {"description", "dueDate", "dueTime"} & set(data)


def test_cenario_3_3_o_responsavel_nao_edita(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _patch(tasks_app, task.id, {"dueDate": "2026-12-10"}, "bruno")

    assert_error_example(response, 409, "TaskActionNotAllowed")
    _assert_unchanged(tasks_app, task)


def test_cenario_3_4_troca_por_colega_da_mesma_propriedade(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    data = _ok(_patch(tasks_app, task.id, {"assigneeId": "carla"}))

    assert (data["assigneeId"], data["reminder"]) == ("carla", False)
    assert [item["id"] for item in _box(tasks_app, "carla", "received")] == [task.id]


@pytest.mark.parametrize("assignee", ["de-fora", "inativo", "inexistente"])
def test_cenario_3_4_responsavel_inelegivel_da_400_igual_nos_tres_casos(
    tasks_app: TasksTestApp, assignee: str
) -> None:
    task = store_one(tasks_app)

    response = _patch(tasks_app, task.id, {"assigneeId": assignee})

    _assert_invalid(response, {"field": "assigneeId", "reason": "assignee_not_eligible"})
    assert assignee not in response.text
    _assert_unchanged(tasks_app, task)


def test_cenario_3_5_lembrete_com_colega_vira_tarefa(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, assignee_id="ana")

    data = _ok(_patch(tasks_app, task.id, {"assigneeId": "bruno"}))

    assert data["reminder"] is False
    assert _box(tasks_app, "ana", "reminders") == []
    assert [item["id"] for item in _box(tasks_app, "ana", "sent")] == [task.id]
    assert [item["id"] for item in _box(tasks_app, "bruno", "received")] == [task.id]


def test_cenario_3_6_enviada_com_quem_criou_vira_lembrete(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    data = _ok(_patch(tasks_app, task.id, {"assigneeId": "ana"}))

    assert (data["assigneeId"], data["reminder"]) == ("ana", True)
    assert _box(tasks_app, "ana", "sent") == _box(tasks_app, "bruno", "received") == []
    assert [item["id"] for item in _box(tasks_app, "ana", "reminders")] == [task.id]


def test_cenario_3_8_prazo_no_passado_fica_atrasado(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    data = _ok(_patch(tasks_app, task.id, {"dueDate": "2026-12-07"}))

    assert data["overdue"] is True
    [item] = _box(tasks_app, "bruno", "received")
    assert (item["dueGroup"], item["overdue"]) == ("overdue", True)


# O cenario 3.7 sao os dois primeiros casos.
@pytest.mark.parametrize(
    ("body", "details"),
    [
        ({"title": ""}, {"field": "title", "reason": "required"}),
        ({"title": "   "}, {"field": "title", "reason": "required"}),
        ({"title": None}, {"field": "title", "reason": "invalid_format"}),
        ({"title": "x" * 201}, {"field": "title", "reason": "invalid_format"}),
        ({"description": "x" * 4001}, {"field": "description", "reason": "invalid_format"}),
        ({"assigneeId": None}, {"field": "assigneeId", "reason": "invalid_format"}),
        ({"dueDate": "2026-02-30"}, {"field": "dueDate", "reason": "invalid_format"}),
        ({"dueTime": "10:00"}, {"field": "dueTime", "reason": "due_time_without_date"}),
        ({}, {"reason": "empty_update"}),
        ({"status": "done"}, {"field": "status"}),
        ({"title": "Outro", "version": 1}, {"field": "version"}),
    ],
)
def test_corpo_invalido_da_400(
    tasks_app: TasksTestApp, body: dict[str, Any], details: dict[str, str]
) -> None:
    task = store_one(tasks_app)

    _assert_invalid(_patch(tasks_app, task.id, body), details)

    _assert_unchanged(tasks_app, task)


@pytest.mark.parametrize("if_match", ['"v1"', "qualquer"])
def test_versao_antiga_da_412(tasks_app: TasksTestApp, if_match: str) -> None:
    task = store_one(tasks_app, version=2)

    response = _patch(tasks_app, task.id, {"title": "Outro"}, if_match=if_match)

    assert_error_example(response, 412, "PreconditionFailed")
    _assert_unchanged(tasks_app, task)


def test_sem_if_match_da_428(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _patch(tasks_app, task.id, {"title": task.title}, if_match=None)

    assert_error_example(response, 428, "PreconditionRequired")
    _assert_unchanged(tasks_app, task)


def test_os_mesmos_valores_dao_200_sem_nova_versao(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app, version=2)

    # Ate com a versao antiga: nao ha o que gravar (D4).
    data = _ok(_patch(tasks_app, task.id, {"title": task.title, "assigneeId": "bruno"}))

    assert data["version"] == 2
    _assert_unchanged(tasks_app, task)


def test_terceiro_recebe_404(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _patch(tasks_app, task.id, {"title": "Outro"}, "carla")

    assert_error_example(response, 404, "TaskNotFound")
    _assert_unchanged(tasks_app, task)


def test_sem_permissao_da_403(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    response = _patch(
        tasks_app,
        task.id,
        {"title": "Outro"},
        headers=token("ana", TASKS_CREATE, TASKS_READ),
    )

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_UPDATE}
    _assert_unchanged(tasks_app, task)


def test_usuarios_indisponivel_na_troca_da_503(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)
    tasks_app.users.down = True

    response = _patch(tasks_app, task.id, {"assigneeId": "carla"})

    assert_error_example(response, 503, "ServiceUnavailable")
    _assert_unchanged(tasks_app, task)
