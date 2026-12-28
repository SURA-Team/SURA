"""Contrato de `getTask` da tarefa atribuida (`GET /api/v1/tasks/{taskId}`; T053).

Cenario 2.3 da historia de usuario 2 e D4: quem criou e o responsavel veem; um terceiro
recebe a mesma resposta da tarefa inexistente. Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import pytest
from contract_schema import assert_matches
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture
def task_id(tasks_app: TasksTestApp) -> str:
    tasks_app.users.put("u-1", property_id="p-1", sector_id="s-1")
    tasks_app.users.put("u-2", property_id="p-1", sector_id="s-2")
    tasks_app.users.put("u-3", property_id="p-1", sector_id="s-1")
    headers = {**full_token("u-1"), "Idempotency-Key": "chave-1"}
    response = tasks_app.client.post(
        URL, json={"title": "Repor toalhas", "assigneeId": "u-2"}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["data"]["id"]


@pytest.mark.parametrize("viewer", ["u-1", "u-2"])
def test_cenario_2_3_quem_criou_e_o_responsavel_veem(
    tasks_app: TasksTestApp, task_id: str, viewer: str
) -> None:
    response = tasks_app.client.get(f"{URL}/{task_id}", headers=full_token(viewer))

    assert response.status_code == 200
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert (data["id"], data["createdById"], data["assigneeId"]) == (task_id, "u-1", "u-2")
    assert data["reminder"] is False


def test_cenario_2_3_terceiro_recebe_404_como_inexistente(
    tasks_app: TasksTestApp, task_id: str
) -> None:
    response = tasks_app.client.get(f"{URL}/{task_id}", headers=full_token("u-3"))
    missing = tasks_app.client.get(
        f"{URL}/00000000-0000-4000-8000-000000000000", headers=full_token("u-3")
    )

    assert response.status_code == missing.status_code == 404
    assert response.json()["error"]["code"] == "TASK_NOT_FOUND"
    # A mesma resposta da inexistente, para nao revelar que a tarefa existe.
    assert response.json() == missing.json()
