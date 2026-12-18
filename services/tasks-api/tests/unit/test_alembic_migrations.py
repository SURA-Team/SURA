"""As migracoes criam as tabelas dos modelos e o downgrade as desfaz (SPEC-035, T011;
SPEC-036, T006; SPEC-039, T003).

No modelo de `org-api/tests/unit/test_AlembicMigrations.py`, em SQLite: os `GRANT` e o
`jsonb` so entram no PostgreSQL, e o SQLite nao le o indice por expressao: os indices
e as permissoes sao conferidos nos testes de integracao.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, inspect, text

from tasks_api.infrastructure.database import Base

SERVICE_ROOT = Path(__file__).resolve().parents[2]
MY_TASKS_COLUMNS = {"version", "returned_by", "returned_at", "return_reason"}
MY_TASKS_CHECKS = {
    "ck_tasks_return_complete",
    "ck_tasks_assignee_or_returned",
    "ck_tasks_deletion_reason",
    "ck_tasks_version",
}
MY_TASKS_INDEXES = {"ix_tasks_done_assignee", "ix_tasks_done_created_by"}
# O indice de texto (`ix_tasks_search_text`) so existe no PostgreSQL: a integracao o confere.
SEARCH_INDEXES = {"ix_tasks_assignee_visible"}


def _config(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Config:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("SURA_ENV", "test")
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def test_ha_uma_unica_cabeca(monkeypatch: pytest.MonkeyPatch) -> None:
    config = _config("sqlite+pysqlite://", monkeypatch)

    assert ScriptDirectory.from_config(config).get_heads() == ["20261218_tar004a"]


def test_upgrade_cria_as_tabelas_dos_modelos_e_downgrade_as_remove(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'tasks.db'}"
    config = _config(database_url, monkeypatch)

    command.upgrade(config, "head")
    inspector = inspect(create_engine(database_url))

    for table in Base.metadata.sorted_tables:
        migrated = {column["name"] for column in inspector.get_columns(table.name)}
        assert migrated == {column.name for column in table.columns}, table.name

    command.downgrade(config, "base")

    assert set(inspect(create_engine(database_url)).get_table_names()) == {"alembic_version"}


def _state(engine: Engine) -> tuple[dict[str, bool], set[str | None], set[str]]:
    inspector = inspect(engine)
    columns = {c["name"]: c["nullable"] for c in inspector.get_columns("tasks")}
    checks = {c["name"] for c in inspector.get_check_constraints("tasks")}
    with engine.connect() as connection:
        # Pelo catalogo, porque o SQLAlchemy nao le o indice por expressao do SQLite.
        indexes = set(
            connection.execute(
                text("SELECT name FROM sqlite_master WHERE type = 'index' AND sql IS NOT NULL")
            ).scalars()
        )
    return columns, checks, indexes


def test_downgrade_da_tar002a_remove_so_o_que_ela_criou(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'tasks.db'}"
    config = _config(database_url, monkeypatch)
    engine = create_engine(database_url)

    def state() -> tuple[dict[str, bool], set[str | None], set[str]]:
        return _state(engine)

    command.upgrade(config, "20261204_tar001a")
    before = state()

    command.upgrade(config, "20261208_tar002a")
    columns, checks, indexes = state()
    assert set(columns) == set(before[0]) | MY_TASKS_COLUMNS
    assert columns["assignee_id"] is True
    assert checks == before[1] | MY_TASKS_CHECKS
    assert indexes == before[2] | MY_TASKS_INDEXES

    command.downgrade(config, "20261204_tar001a")
    assert state() == before
    engine.dispose()


def test_tarefa_gravada_recebe_version_1_e_a_devolvida_volta_a_quem_criou_no_downgrade(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'tasks.db'}"
    config = _config(database_url, monkeypatch)
    engine = create_engine(database_url)
    command.upgrade(config, "20261204_tar001a")
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_by, assignee_id, idempotency_key,"
                " created_at, updated_at) VALUES ('t-1', 'Conferir', 'todo', 'u-1', 'u-2', 'k-1',"
                " '2026-12-08 12:00:00', '2026-12-08 12:00:00')"
            )
        )

    command.upgrade(config, "20261208_tar002a")
    with engine.begin() as connection:
        assert connection.execute(text("SELECT version FROM tasks")).scalar_one() == 1
        connection.execute(
            text(
                "UPDATE tasks SET assignee_id = NULL, returned_by = 'u-2',"
                " returned_at = '2026-12-09 12:00:00', return_reason = 'Estou de folga'"
            )
        )

    command.downgrade(config, "20261204_tar001a")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT assignee_id FROM tasks")).scalar_one() == "u-1"
    engine.dispose()


def test_tar004a_cria_a_coluna_nula_e_o_indice_e_o_downgrade_remove_so_eles(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'tasks.db'}"
    config = _config(database_url, monkeypatch)
    engine = create_engine(database_url)
    command.upgrade(config, "20261208_tar002a")
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO tasks (id, title, status, created_by, assignee_id, idempotency_key,"
                " created_at, updated_at) VALUES ('t-1', 'Conferir', 'todo', 'u-1', 'u-2', 'k-1',"
                " '2026-12-08 12:00:00', '2026-12-08 12:00:00')"
            )
        )
    before = _state(engine)

    command.upgrade(config, "20261218_tar004a")
    columns, checks, indexes = _state(engine)
    assert set(columns) == set(before[0]) | {"search_text"}
    assert columns["search_text"] is True
    assert checks == before[1]
    assert indexes == before[2] | SEARCH_INDEXES
    with engine.connect() as connection:
        # A tarefa antiga fica sem texto ate a rotina de preenchimento (D2).
        assert connection.execute(text("SELECT search_text FROM tasks")).scalar_one() is None

    command.downgrade(config, "20261208_tar002a")
    assert _state(engine) == before
    engine.dispose()
