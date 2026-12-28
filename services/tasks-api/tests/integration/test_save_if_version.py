"""Gravacao condicionada pela versao (SPEC-036, T016; D4 e D19).

Rodam so com `TASKS_TEST_POSTGRES_URL` (veja `tests/support/tasks_database.py`).
"""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime, time, timedelta

import pytest
from stubs import FakeManagers, FakeUsers
from tasks_database import requires_postgres

from tasks_api.application.errors import PreconditionFailedError, TaskNotFoundError
from tasks_api.application.reconcile_assignees import ReconcileAssignees
from tasks_api.domain.task import Task, TaskStatus, new_task
from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)
LATER = NOW + timedelta(hours=1)


def _stored(uow: PostgresUnitOfWork, **changes: object) -> Task:
    task = replace(
        new_task(
            task_id=str(uuid.uuid4()),
            title="Repor toalhas",
            created_by="ana",
            assignee_id="bruno",
            idempotency_key=str(uuid.uuid4()),
            now=NOW,
        ),
        assignee_property_id="p-1",
        assignee_sector_id="s-2",
        created_by_property_id="p-1",
        created_by_sector_id="s-1",
        **changes,
    )
    with uow() as repositories:
        repositories.tasks.add(task)
    return task


def _read(uow: PostgresUnitOfWork, task_id: str) -> Task:
    with uow() as repositories:
        task = repositories.tasks.get(task_id)
    assert task is not None
    return task


def test_com_a_versao_certa_grava_tudo_e_soma_1(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    changed = replace(
        task,
        title="Repor lencois",
        description="Na despensa",
        status=TaskStatus.DONE,
        due_date=date(2026, 12, 10),
        due_time=time(9, 30),
        completed_at=LATER,
        updated_at=LATER,
    )

    with unit_of_work() as repositories:
        saved = repositories.tasks.save_if_version(changed, 1)

    assert saved == replace(changed, version=2)
    assert _read(unit_of_work, task.id) == saved


def test_devolucao_e_exclusao_sao_gravadas(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    returned = replace(
        task,
        assignee_id=None,
        assignee_property_id=None,
        assignee_sector_id=None,
        returned_by="bruno",
        returned_at=LATER,
        return_reason="Estou de folga",
    )
    with unit_of_work() as repositories:
        saved = repositories.tasks.save_if_version(returned, 1)
    assert _read(unit_of_work, task.id) == saved

    reminder = _stored(unit_of_work, assignee_id="ana")
    deleted = replace(reminder, deleted_at=LATER, deletion_reason="deleted_by_creator")
    with unit_of_work() as repositories:
        saved = repositories.tasks.save_if_version(deleted, 1)
    assert _read(unit_of_work, reminder.id) == saved


def test_com_a_versao_antiga_nao_grava(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    with unit_of_work() as repositories:
        current = repositories.tasks.save_if_version(replace(task, title="Primeira"), 1)

    with pytest.raises(PreconditionFailedError), unit_of_work() as repositories:
        repositories.tasks.save_if_version(replace(task, title="Segunda"), 1)

    assert _read(unit_of_work, task.id) == current


# 0 e o `If-Match` fora do formato; o ultimo passa do inteiro do banco.
@pytest.mark.parametrize("expected", [0, 2, 9_999_999_999])
def test_versao_diferente_da_lida_nao_grava(
    unit_of_work: PostgresUnitOfWork, expected: int
) -> None:
    task = _stored(unit_of_work)

    with pytest.raises(PreconditionFailedError), unit_of_work() as repositories:
        repositories.tasks.save_if_version(replace(task, title="Outra"), expected)

    assert _read(unit_of_work, task.id) == task


def test_tarefa_que_nao_existe_mais(unit_of_work: PostgresUnitOfWork) -> None:
    missing = replace(_stored(unit_of_work), id=str(uuid.uuid4()))

    with pytest.raises(TaskNotFoundError), unit_of_work() as repositories:
        repositories.tasks.save_if_version(missing, 1)


def test_de_dois_pedidos_simultaneos_so_um_grava(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    both_read = threading.Barrier(2, timeout=10)

    def change(title: str) -> str:
        with unit_of_work() as repositories:
            read = repositories.tasks.get(task.id)
            assert read is not None
            both_read.wait()
            repositories.tasks.save_if_version(replace(read, title=title), 1)
        return title

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(change, title) for title in ("Primeira", "Segunda")]
    errors = [future.exception() for future in futures]

    assert sorted(type(error).__name__ for error in errors) == [
        "NoneType",
        "PreconditionFailedError",
    ]
    [winner] = [future.result() for future, error in zip(futures, errors, strict=True) if not error]
    stored = _read(unit_of_work, task.id)
    assert (stored.title, stored.version) == (winner, 2)


# Reconciliacao (D4 e D19)


def _reconcile(uow: PostgresUnitOfWork, users: FakeUsers) -> None:
    ReconcileAssignees(
        uow, InMemoryAuditTrail(), users, FakeManagers(), now=lambda: LATER
    ).run_pass(None)


def test_troca_e_exclusao_da_reconciliacao_somam_1(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    reminder = _stored(unit_of_work, created_by="bruno")
    users = FakeUsers()
    users.put("ana", property_id="p-1", sector_id="s-1")
    users.put("bruno", "inactive")

    _reconcile(unit_of_work, users)

    reassigned = _read(unit_of_work, task.id)
    assert (reassigned.assignee_id, reassigned.version) == ("ana", 2)
    deleted = _read(unit_of_work, reminder.id)
    assert (deleted.deleted_at, deleted.version) == (LATER, 2)
    # Quem editava com a versao lida antes da troca nao grava por cima.
    with pytest.raises(PreconditionFailedError), unit_of_work() as repositories:
        repositories.tasks.save_if_version(replace(task, title="Outra"), 1)


def test_so_a_propriedade_e_o_setor_nao_somam(unit_of_work: PostgresUnitOfWork) -> None:
    task = _stored(unit_of_work)
    users = FakeUsers()
    users.put("ana", property_id="p-1", sector_id="s-8")
    users.put("bruno", property_id="p-1", sector_id="s-9")

    _reconcile(unit_of_work, users)

    updated = _read(unit_of_work, task.id)
    assert (updated.assignee_sector_id, updated.created_by_sector_id) == ("s-9", "s-8")
    assert updated.version == 1
