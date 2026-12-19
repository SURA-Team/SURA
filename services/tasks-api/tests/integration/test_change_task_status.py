"""Mudanca de status no PostgreSQL (SPEC-036, T035; D4, D7 e SC-005).

Rodam com `TASKS_TEST_POSTGRES_URL`.
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from stored_tasks import NOW, history_of, read, store_one
from tasks_app import TasksTestApp
from tasks_database import requires_postgres

from tasks_api.application.change_task_status import ChangeTaskStatus
from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.domain.audit import AuditAction
from tasks_api.domain.permissions import Principal
from tasks_api.domain.task import Task, TaskStatus
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

LATER = NOW + timedelta(hours=1)


def _change(
    tasks_app: TasksTestApp,
    task_id: str,
    user_id: str,
    target: TaskStatus,
    version: int,
    now: datetime = LATER,
) -> Task:
    use_case = ChangeTaskStatus(
        PostgresUnitOfWork(tasks_app.session_factory), tasks_app.audit, now=lambda: now
    )
    return use_case(
        Principal(user_id, ()),
        task_id,
        target,
        expected_version=version,
        correlation_id="c-1",
    )


def _status_events(tasks_app: TasksTestApp) -> list[str | None]:
    return [
        event.user_id
        for event in tasks_app.audit.list_events()
        if event.action is AuditAction.TASK_STATUS_CHANGED
    ]


def test_cenario_2_4_conclusao_e_reabertura_no_historico(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)

    done = _change(tasks_app, task.id, "bruno", TaskStatus.DONE, 1)
    assert read(tasks_app, task.id) == done
    assert done.completed_at == LATER

    reopened = _change(
        tasks_app, task.id, "ana", TaskStatus.TODO, 2, now=LATER + timedelta(hours=1)
    )
    assert read(tasks_app, task.id) == reopened
    assert (reopened.completed_at, reopened.version) == (None, 3)

    completion, reopening = history_of(tasks_app, task.id)
    assert (completion.action, completion.actor_id) == ("status_changed", "bruno")
    assert list(completion.changes) == [
        {"field": "status", "from": "todo", "to": "done"},
        {"field": "completedAt", "from": None, "to": LATER.isoformat()},
    ]
    assert (reopening.action, reopening.actor_id) == ("status_changed", "ana")
    assert list(reopening.changes) == [
        {"field": "status", "from": "done", "to": "todo"},
        {"field": "completedAt", "from": LATER.isoformat(), "to": None},
    ]
    assert _status_events(tasks_app) == ["bruno", "ana"]


def test_toque_duplo_simultaneo_conclui_uma_vez_so(
    tasks_app: TasksTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    task = store_one(tasks_app)
    both_read = threading.Barrier(2, timeout=10)
    save = PostgresTaskRepository.save_if_version

    def save_after_both_read(
        self: PostgresTaskRepository, changed: Task, expected_version: int
    ) -> Task:
        both_read.wait()
        return save(self, changed, expected_version)

    monkeypatch.setattr(PostgresTaskRepository, "save_if_version", save_after_both_read)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(_change, tasks_app, task.id, user_id, TaskStatus.DONE, 1)
            for user_id in ("ana", "bruno")
        ]
        first, second = (future.result() for future in futures)

    # Os dois recebem a mesma conclusao.
    assert first == second == read(tasks_app, task.id)
    assert (first.status, first.version) == (TaskStatus.DONE, 2)
    assert len(history_of(tasks_app, task.id)) == 1
    assert len(_status_events(tasks_app)) == 1


def test_versao_antiga_de_quem_ainda_ve_e_recusada(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)
    started = _change(tasks_app, task.id, "bruno", TaskStatus.IN_PROGRESS, 1)

    with pytest.raises(PreconditionFailedError):
        _change(tasks_app, task.id, "ana", TaskStatus.DONE, 1)

    assert read(tasks_app, task.id) == started
    assert len(history_of(tasks_app, task.id)) == 1


def test_antigo_responsavel_nao_encontra_a_tarefa(tasks_app: TasksTestApp) -> None:
    task = store_one(tasks_app)
    with tasks_app.session_factory.begin() as session:
        reassigned = PostgresTaskRepository(session).save_if_version(
            replace(task, assignee_id="carla"), 1
        )

    with pytest.raises(TaskNotFoundError):
        _change(tasks_app, task.id, "bruno", TaskStatus.DONE, 1)

    assert read(tasks_app, task.id) == reassigned
    assert history_of(tasks_app, task.id) == []
    assert _status_events(tasks_app) == []


def test_falha_no_historico_desfaz_a_conclusao(
    tasks_app: TasksTestApp, monkeypatch: pytest.MonkeyPatch
) -> None:
    task = store_one(tasks_app)

    def broken_add(self: PostgresHistoryRepository, entry: object) -> None:
        raise RuntimeError("falha simulada no historico")

    monkeypatch.setattr(PostgresHistoryRepository, "add", broken_add)

    with pytest.raises(RuntimeError):
        _change(tasks_app, task.id, "bruno", TaskStatus.DONE, 1)

    assert read(tasks_app, task.id) == task
    assert _status_events(tasks_app) == []
