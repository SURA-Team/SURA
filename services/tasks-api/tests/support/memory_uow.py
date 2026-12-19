"""Repositorios e unidade de trabalho em memoria para os testes unitarios dos casos de uso.

`MemoryTasks.concurrent` simula o pedido concorrente com a mesma `Idempotency-Key`.
`MemoryOutbox` guarda os pedidos de envio dos avisos (SPEC-037, D3).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from datetime import UTC, date, datetime, time

from sura_common.notifications import NotificationEvent

from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.application.ports.repositories import (
    DuplicateIdempotencyKeyError,
    Repositories,
)
from tasks_api.domain.history import HistoryEntry
from tasks_api.domain.my_tasks import BoxCounts, TaskBox, TaskSection
from tasks_api.domain.task import DueGroup, Task, TaskStatus, due_group, due_sort_key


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

    def claim_deadline_candidates(
        self, due_until: date, after: tuple[date, str] | None, limit: int
    ) -> list[Task]:
        rows = sorted(
            (
                task
                for task in self.rows.values()
                if task.status is not TaskStatus.DONE
                and task.deleted_at is None
                and task.assignee_id is not None
                and task.due_date is not None
                and task.deadline_notice_stage < 3
                and task.due_date <= due_until
            ),
            key=lambda task: (task.due_date, task.id),
        )
        if after is not None:
            rows = [task for task in rows if (task.due_date, task.id) > after]
        return rows[:limit]

    def set_deadline_notice_stage(self, task_id: str, stage: int) -> None:
        self.rows[task_id] = replace(self.rows[task_id], deadline_notice_stage=int(stage))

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

    def list_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        section: TaskSection,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
        page: int,
        page_size: int,
    ) -> list[Task]:
        in_box = self._in_box(actor_id, box)
        if section is TaskSection.COMPLETED:
            rows = [task for task in in_box if _completed_since(task, completed_since)]
            rows.sort(key=lambda task: task.completed_at, reverse=True)
        else:
            rows = [task for task in in_box if task.status is not TaskStatus.DONE]
            order = list(DueGroup)
            rows.sort(
                key=lambda task: (order.index(_group(task, today, now_time)), due_sort_key(task))
            )
        return rows[(page - 1) * page_size : page * page_size]

    def count_by_box(
        self,
        actor_id: str,
        box: TaskBox,
        *,
        today: date,
        now_time: time,
        completed_since: datetime,
    ) -> BoxCounts:
        in_box = self._in_box(actor_id, box)
        groups = [_group(task, today, now_time) for task in in_box]
        return BoxCounts(
            *(groups.count(group) for group in DueGroup),
            completed=sum(_completed_since(task, completed_since) for task in in_box),
        )

    # Equipe (SPEC-038): a mesma regra da consulta do repositorio, em memoria.

    def team_open_counts(
        self, member_ids, *, today: date, now_time: time
    ) -> dict[str, tuple[int, int]]:
        counts: dict[str, tuple[int, int]] = {}
        for task in self._assigned_to_team(member_ids):
            if task.status is TaskStatus.DONE:
                continue
            opened, overdue = counts.get(task.assignee_id, (0, 0))
            late = _group(task, today, now_time) is DueGroup.OVERDUE
            counts[task.assignee_id] = (opened + 1, overdue + int(late))
        return counts

    def team_completed_since(self, member_ids, since: datetime):
        return [
            (task.due_date, task.due_time, task.completed_at)
            for task in self._assigned_to_team(member_ids)
            if _completed_since(task, since)
        ]

    def _assigned_to_team(self, member_ids) -> list[Task]:
        wanted = set(member_ids)
        return [
            task
            for task in self.rows.values()
            if task.deleted_at is None
            and task.assignee_id in wanted
            and task.created_by != task.assignee_id
        ]

    def _in_box(self, actor_id: str, box: TaskBox) -> list[Task]:
        mine = {
            TaskBox.REMINDERS: lambda t: t.created_by == actor_id and t.assignee_id == actor_id,
            TaskBox.RECEIVED: lambda t: t.created_by != actor_id and t.assignee_id == actor_id,
            TaskBox.SENT: lambda t: t.created_by == actor_id and t.assignee_id != actor_id,
        }[box]
        return [task for task in self.rows.values() if task.deleted_at is None and mine(task)]


def _group(task: Task, today: date, now_time: time) -> DueGroup | None:
    return due_group(task, datetime.combine(today, now_time, tzinfo=UTC), "UTC")


def _completed_since(task: Task, since: datetime) -> bool:
    return task.status is TaskStatus.DONE and task.completed_at >= since


class MemoryHistory:
    def __init__(self) -> None:
        self.entries: list[HistoryEntry] = []

    def add(self, entry: HistoryEntry) -> None:
        self.entries.append(entry)

    def list_for_task(self, task_id: str) -> list[HistoryEntry]:
        return [entry for entry in self.entries if entry.task_id == task_id]


class MemoryOutbox:
    """Pedidos de envio gravados, pela chave; a chave repetida nao grava outro."""

    def __init__(self) -> None:
        self.events: dict[str, NotificationEvent] = {}

    def stage(self, event: NotificationEvent, now: datetime) -> None:
        self.events.setdefault(event.event_key, event)

    def of_type(self, notification_type: str) -> list[NotificationEvent]:
        return [event for event in self.events.values() if event.type == notification_type]


class MemoryUnitOfWork:
    def __init__(self) -> None:
        self.tasks = MemoryTasks()
        self.history = MemoryHistory()
        self.outbox = MemoryOutbox()

    @contextmanager
    def __call__(self) -> Iterator[Repositories]:
        yield Repositories(tasks=self.tasks, history=self.history, outbox=self.outbox)
