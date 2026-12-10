"""Tarefa atribuida no banco (T054; cenario 2.4, DEC-035 e FR-014).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import threading
import uuid
from typing import Any

import pytest
from sqlalchemy import func, select
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel

pytestmark = requires_postgres

URL = "/api/v1/tasks"


@pytest.fixture
def team(tasks_app: TasksTestApp) -> TasksTestApp:
    tasks_app.users.put("u-1", property_id="p-1", sector_id="s-recepcao")
    tasks_app.users.put("u-2", property_id="p-1", sector_id="s-governanca")
    tasks_app.users.put("u-outra", property_id="p-2", sector_id="s-1")
    return tasks_app


def _create(tasks_app: TasksTestApp, body: dict[str, Any], key: str = "chave-1") -> Any:
    headers = {**full_token("u-1"), "Idempotency-Key": key}
    return tasks_app.client.post(URL, json={"title": "Repor toalhas", **body}, headers=headers)


def _counts(tasks_app: TasksTestApp) -> tuple[int, int]:
    with tasks_app.session_factory() as session:
        return (
            session.execute(select(func.count()).select_from(TaskModel)).scalar_one(),
            session.execute(select(func.count()).select_from(TaskHistoryModel)).scalar_one(),
        )


def test_cenario_2_4_atribuicao_recusada_nao_grava_nada(team: TasksTestApp) -> None:
    response = _create(team, {"assigneeId": "u-outra"})

    assert response.status_code == 400
    assert _counts(team) == (0, 0)


def test_tarefa_atribuida_guarda_propriedade_e_setor_dos_dois(team: TasksTestApp) -> None:
    response = _create(team, {"assigneeId": "u-2"})
    task_id = uuid.UUID(response.json()["data"]["id"])

    with team.session_factory() as session:
        row = session.get(TaskModel, task_id)

    assert row is not None
    assert (row.created_by, row.assignee_id) == ("u-1", "u-2")
    assert (row.assignee_property_id, row.assignee_sector_id) == ("p-1", "s-governanca")
    assert (row.created_by_property_id, row.created_by_sector_id) == ("p-1", "s-recepcao")
    assert _counts(team) == (1, 1)


def test_pedidos_simultaneos_com_a_mesma_chave_geram_uma_tarefa(team: TasksTestApp) -> None:
    barrier = threading.Barrier(2)
    original_lookup = team.users.lookup

    def slow_lookup(ids: Any, correlation_id: str | None) -> Any:
        # Os dois pedidos passam pela leitura da chave antes de qualquer gravacao.
        barrier.wait(timeout=5)
        return original_lookup(ids, correlation_id)

    team.users.lookup = slow_lookup  # type: ignore[method-assign]
    responses: list[Any] = []

    def send() -> None:
        responses.append(_create(team, {"assigneeId": "u-2"}, key="chave-concorrente"))

    threads = [threading.Thread(target=send) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert sorted(response.status_code for response in responses) == [200, 201]
    assert responses[0].json()["data"]["id"] == responses[1].json()["data"]["id"]
    assert _counts(team) == (1, 1)
    created = [e for e in team.audit.list_events() if e.action is AuditAction.TASK_CREATED]
    assert len(created) == 1
