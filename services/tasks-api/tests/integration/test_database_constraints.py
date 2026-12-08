"""Restricoes do banco `sura_tarefas` (SPEC-035, T012; data-model.md).

Rodam so com `TASKS_TEST_POSTGRES_URL` (veja `tests/support/tasks_database.py`).
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time
from typing import Any

import pytest
from sqlalchemy import Engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from tasks_database import requires_postgres

from tasks_api.infrastructure.database import Base

pytestmark = requires_postgres

T0 = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


def _insert_task(session: Session, **values: Any) -> uuid.UUID:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "title": "Conferir o estoque",
        "status": "todo",
        "created_by": "u-1",
        "assignee_id": "u-1",
        "idempotency_key": str(uuid.uuid4()),
        "created_at": T0,
        "updated_at": T0,
        **values,
    }
    names = ", ".join(columns)
    params = ", ".join(f":{name}" for name in columns)
    session.execute(text(f"INSERT INTO tasks ({names}) VALUES ({params})"), columns)
    session.flush()
    return columns["id"]


def _insert_history(session: Session, task_id: uuid.UUID, **values: Any) -> None:
    columns: dict[str, Any] = {
        "id": uuid.uuid4(),
        "task_id": task_id,
        "action": "created",
        "actor_type": "user",
        "actor_id": "u-1",
        "occurred_at": T0,
        "changes": "[]",
        **values,
    }
    names = ", ".join(columns)
    params = ", ".join(
        f"CAST(:{name} AS jsonb)" if name == "changes" else f":{name}" for name in columns
    )
    session.execute(text(f"INSERT INTO task_history ({names}) VALUES ({params})"), columns)
    session.flush()


# Idempotencia (D8)


def test_chave_repetida_pelo_mesmo_criador_e_recusada(session: Session) -> None:
    _insert_task(session, idempotency_key="chave-1")

    with pytest.raises(IntegrityError, match="uq_tasks_created_by_idempotency"):
        _insert_task(session, idempotency_key="chave-1")


def test_mesma_chave_por_criadores_diferentes_e_aceita(session: Session) -> None:
    _insert_task(session, idempotency_key="chave-1", created_by="u-1", assignee_id="u-1")
    _insert_task(session, idempotency_key="chave-1", created_by="u-2", assignee_id="u-2")

    assert session.execute(text("SELECT count(*) FROM tasks")).scalar_one() == 2


# Situacao, origem e prazo


@pytest.mark.parametrize("status", ["todo", "inProgress", "done"])
def test_status_do_contrato_e_aceito(session: Session, status: str) -> None:
    _insert_task(session, status=status)


@pytest.mark.parametrize("status", ["pending", "DONE", "in_progress"])
def test_status_fora_do_contrato_e_recusado(session: Session, status: str) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_status"):
        _insert_task(session, status=status)


def test_origem_com_as_duas_colunas_e_aceita(session: Session) -> None:
    _insert_task(
        session,
        source_type="chatMessage",
        source_conversation_id="conv-1",
        source_message_id="msg-1",
    )


@pytest.mark.parametrize(
    "values",
    [
        {"source_type": "chatMessage"},
        {"source_type": "chatMessage", "source_conversation_id": "conv-1"},
        {"source_type": "chatMessage", "source_message_id": "msg-1"},
        {"source_conversation_id": "conv-1", "source_message_id": "msg-1"},
        {"source_type": "email", "source_conversation_id": "c", "source_message_id": "m"},
    ],
)
def test_origem_incompleta_e_recusada(session: Session, values: dict[str, str]) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_source"):
        _insert_task(session, **values)


def test_hora_sem_data_e_recusada(session: Session) -> None:
    with pytest.raises(IntegrityError, match="ck_tasks_due_time_with_date"):
        _insert_task(session, due_time=time(15, 30))


def test_data_com_e_sem_hora_e_aceita(session: Session) -> None:
    _insert_task(session, due_date=date(2026, 12, 10))
    _insert_task(session, due_date=date(2026, 12, 10), due_time=time(15, 30))


# Historico


def test_historico_de_usuario_sem_autor_e_recusado(session: Session) -> None:
    task_id = _insert_task(session)

    with pytest.raises(IntegrityError, match="ck_task_history_user_actor"):
        _insert_history(session, task_id, actor_type="user", actor_id=None)


def test_historico_do_sistema_sem_autor_e_aceito(session: Session) -> None:
    task_id = _insert_task(session)

    _insert_history(
        session,
        task_id,
        action="assignee_changed_by_system",
        actor_type="system",
        actor_id=None,
        reason="assignee_inactivated",
    )


def test_historico_de_tarefa_inexistente_e_recusado(session: Session) -> None:
    with pytest.raises(IntegrityError, match="fk_task_history_task_id"):
        _insert_history(session, uuid.uuid4())


def test_tarefa_com_historico_nao_e_apagada_em_cascata(session: Session) -> None:
    task_id = _insert_task(session)
    _insert_history(session, task_id)

    with pytest.raises(IntegrityError, match="fk_task_history_task_id"):
        session.execute(text("DELETE FROM tasks WHERE id = :id"), {"id": task_id})
        session.flush()


# Indices


def test_indices_da_migracao_sao_os_dos_modelos(clean_engine: Engine) -> None:
    migrated = {
        index["name"]
        for index in inspect(clean_engine).get_indexes("tasks")
        # O indice da restricao unica e criado pelo proprio PostgreSQL.
        if not index.get("duplicates_constraint")
    }

    assert migrated == {index.name for index in Base.metadata.tables["tasks"].indexes}
