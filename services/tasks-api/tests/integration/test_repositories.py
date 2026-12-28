"""Repositorios PostgreSQL do tasks-api (SPEC-035, T022).

Rodam so com `TASKS_TEST_POSTGRES_URL` (veja `tests/support/tasks_database.py`).
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time

import pytest
from sqlalchemy import Engine, text
from tasks_database import requires_postgres

from tasks_api.application.ports.repositories import DuplicateIdempotencyKeyError
from tasks_api.domain.history import creation_entry
from tasks_api.domain.task import SourceType, Task, TaskSource, new_task
from tasks_api.infrastructure.postgres_history_repository import (
    PostgresHistoryRepository,
)
from tasks_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork

pytestmark = requires_postgres

NOW = datetime(2026, 12, 8, 15, 0, tzinfo=UTC)


def _task(**values: object) -> Task:
    defaults: dict[str, object] = {
        "task_id": str(uuid.uuid4()),
        "title": "Conferir o estoque",
        "created_by": "u-1",
        "idempotency_key": str(uuid.uuid4()),
        "now": NOW,
    }
    return new_task(**{**defaults, **values})  # type: ignore[arg-type]


def _count(engine: Engine, table: str) -> int:
    with engine.connect() as connection:
        return connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


def test_grava_e_le_a_tarefa_com_o_historico_na_mesma_transacao(
    unit_of_work: PostgresUnitOfWork,
) -> None:
    task = _task(
        description="Na despensa",
        assignee_id="u-2",
        due_date=date(2026, 12, 10),
        due_time=time(9, 30),
        source=TaskSource(SourceType.CHAT_MESSAGE, "conv-1", "msg-1"),
    )

    with unit_of_work() as repositories:
        repositories.tasks.add(task)
        repositories.history.add(creation_entry(task, correlation_id="corr-1"))

    with unit_of_work() as repositories:
        stored = repositories.tasks.get(task.id)
        history = repositories.history.list_for_task(task.id)
        by_key = repositories.tasks.get_by_idempotency_key("u-1", task.idempotency_key)

    assert stored == task
    assert by_key == task
    [entry] = history
    assert entry == creation_entry(task, correlation_id="corr-1")


def test_erro_desfaz_a_tarefa_e_o_historico(
    unit_of_work: PostgresUnitOfWork, clean_engine: Engine
) -> None:
    task = _task()

    with pytest.raises(RuntimeError), unit_of_work() as repositories:
        repositories.tasks.add(task)
        repositories.history.add(creation_entry(task, correlation_id=None))
        raise RuntimeError("falha depois de gravar")

    assert _count(clean_engine, "tasks") == 0
    assert _count(clean_engine, "task_history") == 0


def test_chave_repetida_avisa_sem_derrubar_a_transacao(unit_of_work: PostgresUnitOfWork) -> None:
    first = _task(idempotency_key="chave-1")
    second = _task(idempotency_key="chave-1")

    with unit_of_work() as repositories:
        repositories.tasks.add(first)

    with unit_of_work() as repositories:
        with pytest.raises(DuplicateIdempotencyKeyError):
            repositories.tasks.add(second)
        # A transacao continua valida: da para ler a tarefa do primeiro pedido.
        existing = repositories.tasks.get_by_idempotency_key("u-1", "chave-1")

    assert existing is not None
    assert existing.id == first.id


def test_tarefa_inexistente_ou_id_invalido_volta_nula(unit_of_work: PostgresUnitOfWork) -> None:
    with unit_of_work() as repositories:
        assert repositories.tasks.get(str(uuid.uuid4())) is None
        assert repositories.tasks.get("nao-e-uuid") is None


def test_repositorio_do_historico_nao_tem_alteracao_nem_exclusao() -> None:
    public = {name for name in dir(PostgresHistoryRepository) if not name.startswith("_")}

    assert public == {"add", "list_for_task"}
