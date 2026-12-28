"""Permissoes de `createTask` e `getTask` (T034; D3; caso de borda "Perfil sem a permissao").

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from typing import Any

import pytest
from contract_schema import assert_matches
from sqlalchemy import func, select
from tasks_app import TasksTestApp, full_token, token
from tasks_database import requires_postgres

from tasks_api.domain.permissions import TASKS_CREATE, TASKS_READ
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"
BODY = {"title": "Conferir o cofre"}


def _post(tasks_app: TasksTestApp, headers: dict[str, str]) -> Any:
    return tasks_app.client.post(
        URL, json=BODY, headers={**headers, "Idempotency-Key": str(uuid.uuid4())}
    )


def _nothing_stored(tasks_app: TasksTestApp) -> bool:
    with tasks_app.session_factory() as session:
        tasks = session.execute(select(func.count()).select_from(TaskModel)).scalar_one()
        history = session.execute(
            select(func.count()).select_from(TaskHistoryModel)
        ).scalar_one()
    return tasks == history == 0


def _existing_task(tasks_app: TasksTestApp) -> str:
    response = _post(tasks_app, full_token("u-1"))
    assert response.status_code == 201
    return response.json()["data"]["id"]


def test_sem_permissao_de_criar_da_403_e_nada_e_gravado(tasks_app: TasksTestApp) -> None:
    response = _post(tasks_app, token("u-1", TASKS_READ))

    assert response.status_code == 403
    assert_matches(response.json(), "Error")
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_CREATE}
    assert _nothing_stored(tasks_app)


def test_sem_permissao_de_ler_da_403(tasks_app: TasksTestApp) -> None:
    task_id = _existing_task(tasks_app)

    response = tasks_app.client.get(f"{URL}/{task_id}", headers=token("u-1", TASKS_CREATE))

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": TASKS_READ}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer recusado"}])
def test_sem_token_ou_token_recusado_da_401(
    tasks_app: TasksTestApp, headers: dict[str, str]
) -> None:
    created = _post(tasks_app, headers)
    read = tasks_app.client.get(f"{URL}/{uuid.uuid4()}", headers=headers)

    for response in (created, read):
        assert response.status_code == 401
        assert_matches(response.json(), "Error")
        assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert _nothing_stored(tasks_app)


def test_auth_api_indisponivel_da_503_e_nada_e_gravado(tasks_app: TasksTestApp) -> None:
    task_id = _existing_task(tasks_app)
    tasks_app.auth.down = True

    created = _post(tasks_app, full_token("u-1"))
    read = tasks_app.client.get(f"{URL}/{task_id}", headers=full_token("u-1"))

    for response in (created, read):
        assert response.status_code == 503
        assert_matches(response.json(), "Error")
        assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    with tasks_app.session_factory() as session:
        assert session.execute(select(func.count()).select_from(TaskModel)).scalar_one() == 1
