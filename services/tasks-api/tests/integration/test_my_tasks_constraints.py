"""Restricoes da migracao `tar002a` (SPEC-036, T007; data-model.md, "Restricoes novas").

Rodam so com `TASKS_TEST_POSTGRES_URL` (veja `tests/support/tasks_database.py`).
"""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from tasks_database import SERVICE_ROOT, postgres_url, requires_postgres

pytestmark = requires_postgres

T0 = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
RETURNED = {
    "assignee_id": None,
    "returned_by": "u-2",
    "returned_at": T0,
    "return_reason": "Estou de folga",
}


def _insert(session: Session, **values: Any) -> uuid.UUID:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "title": "Conferir o estoque",
        "status": "todo",
        "created_by": "u-1",
        "assignee_id": "u-2",
        "idempotency_key": str(uuid.uuid4()),
        "created_at": T0,
        "updated_at": T0,
        **values,
    }
    names = ", ".join(columns)
    params = ", ".join(f":{name}" for name in columns)
    session.execute(text(f"INSERT INTO tasks ({names}) VALUES ({params})"), columns)
    return columns["id"]


def test_tarefa_sem_version_recebe_1(session: Session) -> None:
    task_id = _insert(session)

    version = session.execute(
        text("SELECT version FROM tasks WHERE id = :id"), {"id": task_id}
    ).scalar_one()
    assert version == 1


def test_version_0_e_recusada(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_version"):
        _insert(session, version=0)


def test_devolvida_completa_e_aceita(session: Session) -> None:
    _insert(session, **RETURNED)


@pytest.mark.parametrize("missing", ["returned_by", "returned_at", "return_reason"])
def test_devolucao_incompleta_e_recusada(session: Session, missing: str) -> None:
    # Com `returned_at` nulo, a outra restricao tambem recusa: o banco aponta uma das duas.
    with pytest.raises(
        IntegrityError, match="ck_tasks_return_complete|ck_tasks_assignee_or_returned"
    ):
        _insert(session, **{**RETURNED, missing: None})


def test_so_a_data_da_devolucao_e_recusada(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_return_complete"):
        _insert(session, assignee_id=None, returned_at=T0)


def test_sem_responsavel_e_sem_devolucao_e_recusada(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_assignee_or_returned"):
        _insert(session, assignee_id=None)


def test_responsavel_com_devolucao_e_recusado(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_assignee_or_returned"):
        _insert(session, **{**RETURNED, "assignee_id": "u-2"})


@pytest.mark.parametrize("reason", ["assignee_inactivated", "deleted_by_creator", None])
def test_motivo_de_exclusao_da_lista_e_aceito(session: Session, reason: str | None) -> None:
    _insert(session, deleted_at=T0, deletion_reason=reason)


def test_motivo_de_exclusao_fora_da_lista_e_recusado(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_deletion_reason"):
        _insert(session, deleted_at=T0, deletion_reason="outro")


# Migracao no PostgreSQL (D20)


@pytest.fixture
def alembic_config(
    clean_engine: Engine, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Config]:
    """Alembic no banco de teste; a ultima migracao volta a valer para os outros testes."""

    monkeypatch.setenv("DATABASE_URL", postgres_url())
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    yield config
    command.upgrade(config, "head")


def test_migracao_desce_e_sobe_com_uma_tarefa_devolvida(
    clean_engine: Engine, alembic_config: Config
) -> None:
    with Session(clean_engine) as session, session.begin():
        _insert(session, **RETURNED)

    command.downgrade(alembic_config, "20261204_tar001a")

    with clean_engine.connect() as connection:
        assert connection.execute(text("SELECT assignee_id FROM tasks")).scalar_one() == "u-1"
    columns = {c["name"]: c["nullable"] for c in inspect(clean_engine).get_columns("tasks")}
    assert columns["assignee_id"] is False
    assert columns.keys().isdisjoint({"version", "returned_by", "returned_at", "return_reason"})

    command.upgrade(alembic_config, "head")

    with clean_engine.connect() as connection:
        assert connection.execute(text("SELECT version FROM tasks")).scalar_one() == 1
