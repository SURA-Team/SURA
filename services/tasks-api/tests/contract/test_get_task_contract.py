"""Contrato de `getTask` (`GET /api/v1/tasks/{taskId}`; T033; SPEC-036, T021).

Cenario 1.4 da historia de usuario 1 e D4: a tarefa e vista so por quem criou e pelo
responsavel; para os demais, a resposta e igual a da tarefa inexistente. Rodam com
`TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import uuid
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from contract_schema import assert_matches
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.task import new_task
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository

pytestmark = requires_postgres

URL = "/api/v1/tasks"


def _create_reminder(tasks_app: TasksTestApp, user_id: str = "u-1") -> dict[str, Any]:
    headers = {**full_token(user_id), "Idempotency-Key": str(uuid.uuid4())}
    response = tasks_app.client.post(URL, json={"title": "Conferir o cofre"}, headers=headers)
    assert response.status_code == 201
    return response.json()["data"]


def _get(tasks_app: TasksTestApp, task_id: str, user_id: str) -> Any:
    return tasks_app.client.get(f"{URL}/{task_id}", headers=full_token(user_id))


def _store(tasks_app: TasksTestApp, **changes: Any) -> str:
    """Grava direto no banco uma tarefa que a API desta fase ainda nao cria."""

    now = datetime.now(UTC)
    task = replace(
        new_task(
            task_id=str(uuid.uuid4()),
            title="Arrumar o quarto 204",
            created_by="u-1",
            idempotency_key=str(uuid.uuid4()),
            now=now,
        ),
        **changes,
    )
    with tasks_app.session_factory.begin() as session:
        PostgresTaskRepository(session).add(task)
    return task.id


def test_cenario_1_4_quem_criou_ve_o_lembrete(tasks_app: TasksTestApp) -> None:
    created = _create_reminder(tasks_app)

    response = _get(tasks_app, created["id"], "u-1")

    assert response.status_code == 200
    assert_matches(response.json(), "TaskEnvelope")
    assert response.json()["data"] == created
    assert created["version"] == 1
    assert created["returned"] is False
    assert "returnInfo" not in created
    assert response.headers["ETag"] == '"v1"'


def test_cenario_1_4_outra_pessoa_recebe_o_mesmo_404_da_inexistente(
    tasks_app: TasksTestApp,
) -> None:
    created = _create_reminder(tasks_app)

    # "u-gestor" faz o papel do gestor organizacional de quem criou: getTask nao abre
    # a tarefa ao gestor (FR-008, D4).
    other = _get(tasks_app, created["id"], "u-gestor")
    missing = _get(tasks_app, str(uuid.uuid4()), "u-gestor")

    assert other.status_code == missing.status_code == 404
    assert_matches(other.json(), "Error")
    assert other.json() == missing.json()
    assert other.json()["error"]["code"] == "TASK_NOT_FOUND"
    assert other.json()["error"]["message"] == "Tarefa não encontrada."


def test_o_responsavel_ve_a_tarefa_atribuida(tasks_app: TasksTestApp) -> None:
    task_id = _store(tasks_app, assignee_id="u-2", created_by_property_id="p-1")

    by_assignee = _get(tasks_app, task_id, "u-2")
    by_creator = _get(tasks_app, task_id, "u-1")

    assert by_assignee.status_code == by_creator.status_code == 200
    assert_matches(by_assignee.json(), "TaskEnvelope")
    assert by_assignee.json()["data"]["reminder"] is False


def test_devolvida_traz_a_devolucao_so_para_quem_criou(tasks_app: TasksTestApp) -> None:
    returned_at = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)
    task_id = _store(
        tasks_app,
        assignee_id=None,
        returned_by="u-2",
        returned_at=returned_at,
        return_reason="Estou de folga",
        version=4,
    )

    response = _get(tasks_app, task_id, "u-1")

    assert response.status_code == 200
    assert_matches(response.json(), "TaskEnvelope")
    data = response.json()["data"]
    assert (data["returned"], data["reminder"], data["version"]) == (True, False, 4)
    assert "assigneeId" not in data
    assert data["returnInfo"] == {
        "returnedById": "u-2",
        "returnedAt": "2026-12-08T15:00:00Z",
        "reason": "Estou de folga",
    }
    assert response.headers["ETag"] == '"v4"'
    # Quem devolveu deixa de ver a tarefa.
    assert _get(tasks_app, task_id, "u-2").status_code == 404


def test_lembrete_excluido_da_404_ate_para_quem_criou(tasks_app: TasksTestApp) -> None:
    task_id = _store(
        tasks_app, deleted_at=datetime.now(UTC), deletion_reason="assignee_inactivated"
    )

    response = _get(tasks_app, task_id, "u-1")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "TASK_NOT_FOUND"


def test_identificador_que_nao_e_de_tarefa_da_404(tasks_app: TasksTestApp) -> None:
    # O identificador e opaco no contrato: um valor que nunca foi devolvido e so inexistente.
    response = _get(tasks_app, "nao-e-uma-tarefa", "u-1")

    assert response.status_code == 404


def test_identificador_longo_demais_da_400(tasks_app: TasksTestApp) -> None:
    response = _get(tasks_app, "x" * 65, "u-1")

    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "taskId"


def test_parametro_de_consulta_desconhecido_da_400(tasks_app: TasksTestApp) -> None:
    created = _create_reminder(tasks_app)

    response = tasks_app.client.get(
        f"{URL}/{created['id']}", params={"expand": "history"}, headers=full_token("u-1")
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"]["field"] == "expand"
