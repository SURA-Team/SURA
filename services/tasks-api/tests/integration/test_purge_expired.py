"""Guarda de 5 anos no banco (SPEC-035, T081; D14, FR-016).

Rodam com `TASKS_TEST_POSTGRES_URL`. As tarefas sao criadas pela API e as datas de
conclusao e de exclusao sao postas direto no banco, porque a conclusao e de outra spec.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy import Connection, event, func, select, text, update
from sqlalchemy.orm import Session
from tasks_app import TasksTestApp, full_token
from tasks_database import requires_postgres

from tasks_api.domain.audit import AuditAction
from tasks_api.infrastructure.database.models import TaskHistoryModel, TaskModel
from tasks_api.jobs import purge_expired as job
from tasks_api.jobs.purge_expired import (
    MAX_BATCH_ATTEMPTS,
    ExpiredTaskPurge,
    PurgeConflictError,
    retention_cutoff,
)

pytestmark = requires_postgres

URL = "/api/v1/tasks"
NOW = datetime(2031, 12, 8, 3, 0, tzinfo=UTC)
OLD = NOW - timedelta(days=5 * 365 + 10)
RECENT = NOW - timedelta(days=5 * 365 - 10)


@pytest.fixture
def team(tasks_app: TasksTestApp) -> TasksTestApp:
    tasks_app.users.put("ana", property_id="p-1", sector_id="s-1")
    tasks_app.users.put("bruno", property_id="p-1", sector_id="s-2")
    return tasks_app


def _create(app: TasksTestApp, assignee: str | None = "bruno") -> uuid.UUID:
    body: dict[str, Any] = {"title": "Repor toalhas"}
    if assignee is not None:
        body["assigneeId"] = assignee
    headers = {**full_token("ana"), "Idempotency-Key": str(uuid.uuid4())}
    response = app.client.post(URL, json=body, headers=headers)
    assert response.status_code == 201, response.text
    return uuid.UUID(response.json()["data"]["id"])


def _set(app: TasksTestApp, task_id: uuid.UUID, **values: Any) -> None:
    with app.session_factory.begin() as session:
        session.execute(update(TaskModel).where(TaskModel.id == task_id).values(**values))


def _exists(app: TasksTestApp, task_id: uuid.UUID) -> bool:
    with app.session_factory() as session:
        return session.get(TaskModel, task_id) is not None


def _history_count(app: TasksTestApp, task_id: uuid.UUID) -> int:
    with app.session_factory() as session:
        return session.execute(
            select(func.count())
            .select_from(TaskHistoryModel)
            .where(TaskHistoryModel.task_id == task_id)
        ).scalar_one()


def _purge(app: TasksTestApp, batch_size: int = 500) -> ExpiredTaskPurge:
    return ExpiredTaskPurge(
        app.session_factory, app.audit, retention_years=5, now=lambda: NOW, batch_size=batch_size
    )


def _purge_events(app: TasksTestApp) -> list[Any]:
    return [e for e in app.audit.list_events() if e.action is AuditAction.TASKS_PURGED]


def test_apaga_a_concluida_ha_mais_de_5_anos_com_o_historico(team: TasksTestApp) -> None:
    old_done = _create(team)
    _set(team, old_done, status="done", completed_at=OLD)
    assert _history_count(team, old_done) == 1

    report = _purge(team).run("c-expurgo")

    assert not _exists(team, old_done)
    assert _history_count(team, old_done) == 0
    assert (report.purged, report.batches) == (1, 1)
    [event] = _purge_events(team)
    assert event.metadata == {"count": 1}
    assert (event.user_id, event.correlation_id) == (None, "c-expurgo")


def test_mantem_a_aberta_e_a_concluida_ha_menos(team: TasksTestApp) -> None:
    open_task = _create(team)
    _set(team, open_task, created_at=OLD - timedelta(days=400))
    recent_done = _create(team)
    _set(team, recent_done, status="done", completed_at=RECENT)

    report = _purge(team).run(None)

    assert _exists(team, open_task)
    assert _exists(team, recent_done)
    assert report.purged == 0
    assert _purge_events(team) == []


def test_usa_deleted_at_no_lembrete_excluido(team: TasksTestApp) -> None:
    old_deleted = _create(team, assignee=None)
    _set(team, old_deleted, deleted_at=OLD, deletion_reason="assignee_inactivated")
    recent_deleted = _create(team, assignee=None)
    _set(team, recent_deleted, deleted_at=RECENT, deletion_reason="assignee_inactivated")

    _purge(team).run(None)

    assert not _exists(team, old_deleted)
    assert _exists(team, recent_deleted)


def test_lembrete_concluido_e_depois_excluido_conta_da_exclusao(team: TasksTestApp) -> None:
    # SPEC-036, D24 e ADR-046: a conclusao vencida nao basta.
    recent_deleted = _create(team, assignee=None)
    _set(
        team,
        recent_deleted,
        status="done",
        completed_at=OLD,
        deleted_at=RECENT,
        deletion_reason="deleted_by_creator",
    )
    old_deleted = _create(team, assignee=None)
    _set(
        team,
        old_deleted,
        status="done",
        completed_at=OLD - timedelta(days=1),
        deleted_at=OLD,
        deletion_reason="deleted_by_creator",
    )

    report = _purge(team).run(None)

    assert _exists(team, recent_deleted)
    assert not _exists(team, old_deleted)
    assert report.purged == 1


def test_lotes_com_um_evento_por_lote(team: TasksTestApp) -> None:
    ids = [_create(team) for _ in range(5)]
    for task_id in ids:
        _set(team, task_id, status="done", completed_at=OLD)

    report = _purge(team, batch_size=2).run(None)

    assert (report.purged, report.batches) == (5, 3)
    assert [e.metadata["count"] for e in _purge_events(team)] == [2, 2, 1]
    assert not any(_exists(team, task_id) for task_id in ids)


def test_rotina_imprime_o_resumo_com_a_quantidade(team: TasksTestApp) -> None:
    old_done = _create(team)
    _set(team, old_done, status="done", completed_at=OLD)
    records: list[dict[str, Any]] = []

    class Captured(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(json.loads(record.getMessage()))

    logger = logging.getLogger("test_purge_expired")
    logger.handlers[:] = [Captured()]
    logger.propagate = False
    logger.setLevel(logging.INFO)

    assert job.main(_purge(team), logger) == 0

    [summary] = records
    assert summary["eventType"] == "tasks_purge_finished"
    assert (summary["purged"], summary["batches"]) == (1, 1)


def test_corte_no_29_de_fevereiro() -> None:
    leap = datetime(2032, 2, 29, 12, 0, tzinfo=UTC)

    assert retention_cutoff(leap, 5) == datetime(2027, 2, 28, 12, 0, tzinfo=UTC)


# A tarefa muda entre a selecao e o DELETE (revisao da SPEC-036; D7 e D12).


def _reopen(session: Session, task_id: uuid.UUID) -> None:
    """A reabertura como `changeTaskStatus` grava: a tarefa e o historico juntos."""

    session.execute(
        update(TaskModel)
        .where(TaskModel.id == task_id)
        .values(status="todo", completed_at=None, version=TaskModel.version + 1)
    )
    _add_history(session, task_id)


def _add_history(session: Session, task_id: uuid.UUID) -> None:
    session.add(
        TaskHistoryModel(
            task_id=task_id,
            action="status_changed",
            actor_type="user",
            actor_id="ana",
            occurred_at=NOW,
            changes=[],
        )
    )
    session.flush()


@contextmanager
def _before_delete(
    app: TasksTestApp, table: str, action: Callable[[Session], None], *, times: int = 1
) -> Iterator[None]:
    """Roda e confirma `action`, noutra conexao, antes do DELETE de `table` no expurgo."""

    engine = app.session_factory.kw["bind"]
    remaining = [times]

    def intercept(
        connection: Connection, cursor: Any, statement: str, *args: Any
    ) -> None:
        if statement.startswith(f"DELETE FROM {table} ") and remaining[0] > 0:
            remaining[0] -= 1
            with app.session_factory.begin() as session:
                action(session)

    event.listen(engine, "before_cursor_execute", intercept)
    try:
        yield
    finally:
        event.remove(engine, "before_cursor_execute", intercept)


def _expired(app: TasksTestApp) -> uuid.UUID:
    task_id = _create(app)
    _set(app, task_id, status="done", completed_at=OLD)
    return task_id


def _wait_for_blocked_connection(app: TasksTestApp) -> None:
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        with app.session_factory() as session:
            blocked = session.execute(
                text(
                    "SELECT count(*) FROM pg_stat_activity "
                    "WHERE datname = current_database() AND wait_event_type = 'Lock'"
                )
            ).scalar_one()
        if blocked:
            return
        time.sleep(0.02)
    raise AssertionError("O expurgo nao chegou a esperar a reabertura.")


def test_reaberta_depois_da_selecao_fica_com_o_historico(team: TasksTestApp) -> None:
    reopened, expired = _expired(team), _expired(team)

    with _before_delete(team, "task_history", lambda session: _reopen(session, reopened)):
        report = _purge(team).run(None)

    assert _exists(team, reopened)
    assert _history_count(team, reopened) == 2
    assert not _exists(team, expired)
    assert (report.purged, report.batches) == (1, 1)
    assert [e.metadata["count"] for e in _purge_events(team)] == [1]


def test_expurgo_espera_a_reabertura_em_curso_e_nao_apaga(team: TasksTestApp) -> None:
    reopened, expired = _expired(team), _expired(team)

    with ThreadPoolExecutor(max_workers=1) as pool:
        with team.session_factory.begin() as session:
            _reopen(session, reopened)
            # A tarefa ainda aparece concluida para o expurgo, que para na linha travada.
            future = pool.submit(_purge(team).run, None)
            _wait_for_blocked_connection(team)
        report = future.result(timeout=10)

    assert _exists(team, reopened)
    assert _history_count(team, reopened) == 2
    assert not _exists(team, expired)
    assert report.purged == 1


def test_historico_novo_no_meio_do_lote_refaz_o_lote(team: TasksTestApp) -> None:
    expired = _expired(team)

    with _before_delete(team, "tasks", lambda session: _add_history(session, expired)):
        report = _purge(team).run(None)

    assert not _exists(team, expired)
    assert _history_count(team, expired) == 0
    assert report.purged == 1


def test_lote_que_sempre_muda_para_sem_apagar_nada(team: TasksTestApp) -> None:
    expired = _expired(team)

    with (
        _before_delete(
            team,
            "tasks",
            lambda session: _add_history(session, expired),
            times=MAX_BATCH_ATTEMPTS,
        ),
        pytest.raises(PurgeConflictError),
    ):
        _purge(team).run(None)

    assert _exists(team, expired)
    assert _history_count(team, expired) == 1 + MAX_BATCH_ATTEMPTS
    assert _purge_events(team) == []
