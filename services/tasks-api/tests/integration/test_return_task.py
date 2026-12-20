"""Devolucao no PostgreSQL (SPEC-036, T054; D5, D12 e cenario 4.6).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from dataclasses import replace

import pytest
from stored_tasks import NOW, freeze_clock, history_of, read, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)

pytestmark = requires_postgres


@pytest.fixture
def task(tasks_app: TasksTestApp) -> Task:
    freeze_clock(tasks_app)
    return store_one(
        tasks_app,
        status=TaskStatus.IN_PROGRESS,
        assignee_property_id="p-1",
        assignee_sector_id="s-governanca",
        created_by_property_id="p-1",
        created_by_sector_id="s-recepcao",
    )


def _return(tasks_app: TasksTestApp, task_id: str) -> int:
    response = tasks_app.client.post(
        f"/api/v1/tasks/{task_id}/return",
        json={"reason": " Estou de folga "},
        headers={**full_token("bruno"), "If-Match": '"v1"'},
    )
    return response.status_code


def test_cenario_4_6_grava_a_devolucao_e_o_historico(tasks_app: TasksTestApp, task: Task) -> None:
    assert _return(tasks_app, task.id) == 204

    assert read(tasks_app, task.id) == replace(
        task,
        status=TaskStatus.TODO,
        assignee_id=None,
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by="bruno",
        returned_at=NOW,
        return_reason="Estou de folga",
        version=2,
    )
    [entry] = history_of(tasks_app, task.id)
    assert (entry.action, entry.actor_type, entry.actor_id, entry.occurred_at) == (
        "returned",
        "user",
        "bruno",
        NOW,
    )
    assert entry.reason is None
    assert list(entry.changes) == [
        {"field": "assigneeId", "from": "bruno", "to": None},
        {"field": "status", "from": "inProgress", "to": "todo"},
        {"field": "returnedById", "from": None, "to": "bruno"},
        {"field": "returnReason", "from": None, "to": "Estou de folga"},
    ]
    [event] = tasks_app.audit.list_events()
    assert (event.action, event.user_id) == (AuditAction.TASK_RETURNED, "bruno")
    # O motivo fica so no historico.
    assert "folga" not in repr(event)


def test_toque_duplo_devolve_uma_vez_so(tasks_app: TasksTestApp, task: Task) -> None:
    # Na segunda vez, quem devolveu ja nao ve a tarefa.
    assert [_return(tasks_app, task.id) for _ in range(2)] == [204, 404]

    assert len(history_of(tasks_app, task.id)) == 1


def test_falha_no_historico_desfaz_a_devolucao(
    tasks_app: TasksTestApp, task: Task, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_add(self: PostgresHistoryRepository, entry: object) -> None:
        raise RuntimeError("falha simulada no historico")

    monkeypatch.setattr(PostgresHistoryRepository, "add", broken_add)

    with pytest.raises(RuntimeError):
        _return(tasks_app, task.id)

    assert read(tasks_app, task.id) == task
    assert tasks_app.audit.list_events() == []
