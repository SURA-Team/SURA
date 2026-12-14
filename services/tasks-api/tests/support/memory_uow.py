"""Repositorios e unidade de trabalho em memoria para os testes unitarios dos casos de uso.

`MemoryTasks.concurrent` simula o pedido concorrente com a mesma `Idempotency-Key`.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace

from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.application.ports.repositories import (
    DuplicateIdempotencyKeyError,
    Repositories,
)
from tasks_api.domain.history import HistoryEntry
from tasks_api.domain.task import Task, TaskStatus


class MemoryTasks:
    def __init__(self) -> None:
        self.rows: dict[str, Task] = {}
        # Simula o pedido concorrente: a chave ja foi gravada por outro, que ainda nao
        # aparecia na primeira leitura.
        self.concurrent: Task | None = None

    def add(self, task: Task) -> None:
        if self.concurrent is not None:
            self.rows[self.concurrent.id] = self.concurrent
            raise DuplicateIdempotencyKeyError
        self.rows[task.id] = task

    def get(self, task_id: str) -> Task | None:
        return self.rows.get(task_id)

    def get_by_idempotency_key(self, created_by: str, idempotency_key: str) -> Task | None:
        return next(
            (
                task
                for task in self.rows.values()
                if (task.created_by, task.idempotency_key) == (created_by, idempotency_key)
            ),
            None,
        )


    def list_open(self) -> list[Task]:
        return [
            task
            for task in self.rows.values()
            if task.status is not TaskStatus.DONE and task.deleted_at is None
        ]

    def get_for_update(self, task_id: str) -> Task | None:
        return self.rows.get(task_id)

    def update(self, task: Task) -> None:
        self.rows[task.id] = task

    def save_if_version(self, task: Task, expected_version: int) -> Task:
        if task.version != expected_version:
            raise PreconditionFailedError
        stored = self.rows.get(task.id)
        if stored is None:
            raise TaskNotFoundError
        if stored.version != expected_version:
            raise PreconditionFailedError
        saved = replace(task, version=expected_version + 1)
        self.rows[task.id] = saved
        return saved


class MemoryHistory:
    def __init__(self) -> None:
        self.entries: list[HistoryEntry] = []

    def add(self, entry: HistoryEntry) -> None:
        self.entries.append(entry)

    def list_for_task(self, task_id: str) -> list[HistoryEntry]:
        return [entry for entry in self.entries if entry.task_id == task_id]


class MemoryUnitOfWork:
    def __init__(self) -> None:
        self.tasks = MemoryTasks()
        self.history = MemoryHistory()

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        yield Repositories(tasks=self.tasks, history=self.history)
