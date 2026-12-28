"""Exclusao do lembrete no PostgreSQL (SPEC-036, T064; D9, D12 e cenario 5.1).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from stored_tasks import NOW, freeze_clock, history_of, read, store_one
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction
from tasks_api.domain.task import Task
from tasks_api.infrastructure.database.models import TaskModel
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.jobs.purge_expired import ExpiredTaskPurge

pytestmark = requires_postgres


@pytest.fixture
def reminder(tasks_app: TasksTestApp) -> Task:
    freeze_clock(tasks_app)
    # Criado ha mais de 5 anos: a guarda nao pode contar da criacao.
    created_at = NOW - timedelta(days=6 * 365)
    return store_one(tasks_app, assignee_id="ana", created_at=created_at, updated_at=created_at)


def _delete(tasks_app: TasksTestApp, task_id: str, version: int = 1) -> int:
    response = tasks_app.client.delete(
        f"/api/v1/tasks/{task_id}",
        headers={**full_token("ana"), "If-Match": f'"v{version}"'},
    )
    return response.status_code


def _purge(tasks_app: TasksTestApp, now: datetime) -> int:
    purge = ExpiredTaskPurge(
        tasks_app.session_factory, tasks_app.audit, retention_years=5, now=lambda: now
    )
    return purge.run(None).purged


def test_cenario_5_1_guarda_a_linha_e_o_historico(tasks_app: TasksTestApp, reminder: Task) -> None:
    edited = tasks_app.client.patch(
        f"/api/v1/tasks/{reminder.id}",
        json={"title": "Comprar toalhas"},
        headers={**full_token("ana"), "If-Match": '"v1"'},
    )
    assert edited.status_code == 200, edited.text

    assert _delete(tasks_app, reminder.id, version=2) == 204

    assert read(tasks_app, reminder.id) == replace(
        reminder,
        title="Comprar toalhas",
        deleted_at=NOW,
        deletion_reason="deleted_by_creator",
        updated_at=NOW,
        version=3,
    )
    entries = history_of(tasks_app, reminder.id)
    assert sorted(entry.action for entry in entries) == ["deleted", "updated"]
    [deleted] = [entry for entry in entries if entry.action == "deleted"]
    assert (deleted.actor_type, deleted.actor_id, deleted.occurred_at) == ("user", "ana", NOW)
    assert deleted.reason is None
    assert list(deleted.changes) == [
        {"field": "deletedAt", "from": None, "to": NOW.isoformat()}
    ]
    event = tasks_app.audit.list_events()[-1]
    assert (event.action, event.resource_id, event.user_id) == (
        AuditAction.REMINDER_DELETED,
        reminder.id,
        "ana",
    )
    assert "toalhas" not in repr(event)


def test_cenario_5_1_a_guarda_conta_da_exclusao(tasks_app: TasksTestApp, reminder: Task) -> None:
    assert _delete(tasks_app, reminder.id) == 204

    assert _purge(tasks_app, NOW + timedelta(days=5 * 365 - 10)) == 0
    assert len(history_of(tasks_app, reminder.id)) == 1

    assert _purge(tasks_app, NOW + timedelta(days=5 * 365 + 10)) == 1
    with tasks_app.session_factory() as session:
        assert session.query(TaskModel).count() == 0
    assert history_of(tasks_app, reminder.id) == []


def test_toque_duplo_exclui_uma_vez_so(tasks_app: TasksTestApp, reminder: Task) -> None:
    assert [_delete(tasks_app, reminder.id) for _ in range(2)] == [204, 404]

    assert len(history_of(tasks_app, reminder.id)) == 1


def test_falha_no_historico_desfaz_a_exclusao(
    tasks_app: TasksTestApp, reminder: Task, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken_add(self: PostgresHistoryRepository, entry: object) -> None:
        raise RuntimeError("falha simulada no historico")

    monkeypatch.setattr(PostgresHistoryRepository, "add", broken_add)

    with pytest.raises(RuntimeError):
        _delete(tasks_app, reminder.id)

    assert read(tasks_app, reminder.id) == reminder
    assert tasks_app.audit.list_events() == []
