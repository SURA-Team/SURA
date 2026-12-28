"""O historico nao se altera nem se apaga pelo servico (T066; cenario 4.2, D12, ADR-029).

Confere as permissoes de banco da migracao: `sura_tarefas_app` so le e inclui em
`task_history`; `sura_tarefas_expurgo` pode apagar (D14), e a rotina de expurgo roda com ele (T080).

Os comandos rodam com `SET ROLE`, que vale as permissoes do papel sem precisar da senha
dele. Para isso, o teste usa:

- `TASKS_TEST_ADMIN_POSTGRES_URL`, de um usuario com `CREATEROLE` ou superusuario no
  mesmo banco de `TASKS_TEST_POSTGRES_URL`: os papeis que faltarem sao criados com senhas
  de teste, e as permissoes da migracao sao dadas de novo; ou
- so `TASKS_TEST_POSTGRES_URL`, quando o usuario dele ja pode assumir os dois papeis.

Sem nenhum dos dois, o teste e pulado com o motivo.
"""

from __future__ import annotations

import importlib.util
import os
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from types import ModuleType

import pytest
from sqlalchemy import Connection, Engine, event, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session, sessionmaker
from tasks_database import SERVICE_ROOT, requires_postgres

from tasks_api.infrastructure.audit import InMemoryAuditTrail
from tasks_api.infrastructure.database import create_database_engine
from tasks_api.jobs.purge_expired import ExpiredTaskPurge

pytestmark = requires_postgres

ADMIN_URL_ENV = "TASKS_TEST_ADMIN_POSTGRES_URL"
APP_ROLE = "sura_tarefas_app"
PURGE_ROLE = "sura_tarefas_expurgo"
# Senhas so dos papeis criados por este teste, num banco de teste descartavel.
TEST_PASSWORDS = {APP_ROLE: "senha-de-teste-app", PURGE_ROLE: "senha-de-teste-expurgo"}
MIGRATION = SERVICE_ROOT / "alembic" / "versions" / "20261204_tar001a_create_tasks.py"


def _migration() -> ModuleType:
    spec = importlib.util.spec_from_file_location("tar001a", MIGRATION)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _can_set_role(connection: Connection, role: str) -> bool:
    return bool(
        connection.execute(
            text(
                "SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :role) "
                "AND pg_has_role(current_user, :role, 'SET')"
            ),
            {"role": role},
        ).scalar_one()
    )


def _prepare_roles(admin: Engine) -> None:
    """Cria os papeis que faltarem e da as permissoes da migracao (TABLE_GRANTS)."""

    with admin.begin() as connection:
        for role, password in TEST_PASSWORDS.items():
            exists = connection.execute(
                text("SELECT 1 FROM pg_roles WHERE rolname = :role"), {"role": role}
            ).first()
            if exists is None:
                connection.execute(text(f"CREATE ROLE {role} LOGIN PASSWORD '{password}'"))
        for role, tables in _migration().TABLE_GRANTS.items():
            for table, privileges in tables.items():
                connection.execute(text(f"GRANT {privileges} ON TABLE {table} TO {role}"))


@pytest.fixture
def role_engine(clean_engine: Engine) -> Iterator[Engine]:
    """Conexao que pode assumir os dois papeis, com uma tarefa e um item de historico."""

    admin_url = os.environ.get(ADMIN_URL_ENV)
    engine = create_database_engine(admin_url) if admin_url else clean_engine
    try:
        if admin_url:
            _prepare_roles(engine)
        with engine.connect() as connection:
            if not all(_can_set_role(connection, role) for role in TEST_PASSWORDS):
                pytest.skip(
                    f"Defina {ADMIN_URL_ENV} com um usuario que crie papeis, ou de ao "
                    "usuario de TASKS_TEST_POSTGRES_URL a permissao de assumir "
                    f"{APP_ROLE} e {PURGE_ROLE}."
                )
        _seed(clean_engine)
        yield engine
    finally:
        if admin_url:
            engine.dispose()


def _seed(engine: Engine) -> None:
    task_id = uuid.uuid4()
    now = datetime.now(UTC)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_by, assignee_id, "
                "idempotency_key, created_at, updated_at) "
                "VALUES (:id, 'Conferir o cofre', 'todo', 'u-1', 'u-1', 'k-1', :now, :now)"
            ),
            {"id": task_id, "now": now},
        )
        connection.execute(
            text(
                "INSERT INTO task_history (id, task_id, action, actor_type, actor_id, "
                "occurred_at, changes) "
                "VALUES (:id, :task_id, 'created', 'user', 'u-1', :now, '[]')"
            ),
            {"id": uuid.uuid4(), "task_id": task_id, "now": now},
        )


def _as_role(engine: Engine, role: str, statement: str) -> int:
    """Roda `statement` com o papel e confirma; devolve as linhas afetadas."""

    with engine.begin() as connection:
        connection.execute(text(f"SET LOCAL ROLE {role}"))
        return connection.execute(text(statement)).rowcount


def _history_count(engine: Engine) -> int:
    with engine.connect() as connection:
        return connection.execute(text("SELECT count(*) FROM task_history")).scalar_one()


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE task_history SET actor_id = 'outra-pessoa'",
        "DELETE FROM task_history",
    ],
    ids=["update", "delete"],
)
def test_cenario_4_2_servico_nao_altera_nem_apaga_o_historico(
    role_engine: Engine, clean_engine: Engine, statement: str
) -> None:
    with pytest.raises(ProgrammingError) as error:
        _as_role(role_engine, APP_ROLE, statement)

    assert "permission denied" in str(error.value.orig)
    assert _history_count(clean_engine) == 1


def test_servico_le_e_inclui_no_historico(role_engine: Engine) -> None:
    assert _as_role(role_engine, APP_ROLE, "SELECT 1 FROM task_history") == 1
    inserted = _as_role(
        role_engine,
        APP_ROLE,
        "INSERT INTO task_history (id, task_id, action, actor_type, actor_id, occurred_at, "
        f"changes) SELECT '{uuid.uuid4()}', task_id, 'created', 'user', 'u-1', now(), '[]' "
        "FROM task_history LIMIT 1",
    )

    assert inserted == 1


def test_expurgo_apaga_o_historico(role_engine: Engine, clean_engine: Engine) -> None:
    assert _as_role(role_engine, PURGE_ROLE, "DELETE FROM task_history") == 1
    assert _history_count(clean_engine) == 0


def test_expurgo_tambem_nao_altera_o_historico(role_engine: Engine) -> None:
    with pytest.raises(ProgrammingError):
        _as_role(role_engine, PURGE_ROLE, "UPDATE task_history SET actor_id = 'outra-pessoa'")


def test_rotina_de_expurgo_roda_com_o_papel_dele(role_engine: Engine, clean_engine: Engine) -> None:
    # T080: a rotina so usa o que `sura_tarefas_expurgo` pode (SELECT e DELETE).
    with clean_engine.begin() as connection:
        connection.execute(
            text(
                "UPDATE tasks SET status = 'done', completed_at = :old"
            ),
            {"old": datetime(2020, 1, 1, tzinfo=UTC)},
        )
    session_factory = sessionmaker(bind=role_engine)

    @event.listens_for(session_factory, "after_begin")
    def _set_role(session: Session, transaction: object, connection: Connection) -> None:
        connection.execute(text(f"SET LOCAL ROLE {PURGE_ROLE}"))

    report = ExpiredTaskPurge(
        session_factory,
        InMemoryAuditTrail(),
        retention_years=5,
        now=lambda: datetime(2026, 12, 8, tzinfo=UTC),
    ).run(None)

    assert report.purged == 1
    assert _history_count(clean_engine) == 0
