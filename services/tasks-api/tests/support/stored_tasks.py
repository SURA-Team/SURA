"""Tarefas gravadas direto no banco de teste e relogio fixo (SPEC-036, T024, T025, T034 e T035).

Serve aos estados que a API ainda nao cria, como a devolvida e a concluida ha dias.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session, sessionmaker
from tasks_app import TasksTestApp

from tasks_api.api.dependencies import get_clock
from tasks_api.domain.history import HistoryEntry
from tasks_api.domain.task import Task, new_task
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.infrastructure.postgres_task_repository import PostgresTaskRepository

# Terca-feira, 08/12/2026, 12:00 em `America/Sao_Paulo`.
NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)

RETURNED_BY_BRUNO = {
    "assignee_id": None,
    "returned_by": "bruno",
    "returned_at": NOW,
    "return_reason": "Estou de folga",
}


def build_task(**changes: Any) -> Task:
    """Tarefa de "ana" para "bruno", com os campos informados por cima."""

    task = new_task(
        task_id=str(uuid.uuid4()),
        title="Repor toalhas",
        created_by="ana",
        assignee_id="bruno",
        idempotency_key=str(uuid.uuid4()),
        now=NOW,
    )
    return replace(task, **changes)


def store(session_factory: sessionmaker[Session], *tasks: Task) -> None:
    with session_factory.begin() as session:
        repository = PostgresTaskRepository(session)
        for task in tasks:
            repository.add(task)


def store_one(tasks_app: TasksTestApp, **changes: Any) -> Task:
    task = build_task(**changes)
    store(tasks_app.session_factory, task)
    return task


def read(tasks_app: TasksTestApp, task_id: str) -> Task:
    with tasks_app.session_factory() as session:
        task = PostgresTaskRepository(session).get(task_id)
    assert task is not None
    return task


def history_of(tasks_app: TasksTestApp, task_id: str) -> list[HistoryEntry]:
    with tasks_app.session_factory() as session:
        return PostgresHistoryRepository(session).list_for_task(task_id)


def freeze_clock(tasks_app: TasksTestApp, now: datetime = NOW) -> None:
    clock: Callable[[], datetime] = lambda: now
    tasks_app.client.app.dependency_overrides[get_clock] = lambda: clock
