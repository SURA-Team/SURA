"""As migrations criam as mesmas tabelas e colunas dos modelos SQLAlchemy."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from org_api.infrastructure.database import Base

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def test_UpgradeHeadCriaAsTabelasDosModelosEDowngradeAsRemove(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'org.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))

    command.upgrade(config, "head")
    inspector = inspect(create_engine(database_url))

    for table in Base.metadata.sorted_tables:
        migrated = {column["name"] for column in inspector.get_columns(table.name)}
        assert migrated == {column.name for column in table.columns}, table.name

    command.downgrade(config, "base")

    assert set(inspect(create_engine(database_url)).get_table_names()) == {"alembic_version"}


def test_TabelaDeSetoresNaoTemColunaDePresenca(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'org.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))

    command.upgrade(config, "head")
    columns = {column["name"] for column in inspect(create_engine(database_url)).get_columns("sectors")}

    assert "presence" not in columns
    assert {"id", "name", "normalized_name", "type", "status", "version"} <= columns
