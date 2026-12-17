"""A migracao cria as tabelas dos modelos e o downgrade as remove (SPEC-035, T011).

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
from sqlalchemy import create_engine, inspect

from tasks_api.infrastructure.database import Base

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def _config(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Config:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("SURA_ENV", "test")
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def test_ha_uma_unica_cabeca(monkeypatch: pytest.MonkeyPatch) -> None:
    config = _config("sqlite+pysqlite://", monkeypatch)

    assert ScriptDirectory.from_config(config).get_heads() == ["20261204_tar001a"]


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
