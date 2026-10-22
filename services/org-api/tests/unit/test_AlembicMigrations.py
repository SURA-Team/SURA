"""As migrations criam as mesmas tabelas e colunas dos modelos SQLAlchemy."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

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


def test_MigrationDoCodigoNumeraAsPropriedadesExistentesNaOrdemDoCadastro(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Depois do ajuste, toda propriedade ja cadastrada tem codigo, sem repeticao (TASK-ORG-014)."""

    database_url = f"sqlite+pysqlite:///{tmp_path / 'org.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    command.upgrade(config, "20261015_org011a")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        for property_id, document, created_at in [
            ("p-b", "22222222000122", "2026-10-02 10:00:00"),
            ("p-a", "11111111000111", "2026-10-01 10:00:00"),
            ("p-c", "33333333000133", "2026-10-03 10:00:00"),
        ]:
            connection.execute(
                text(
                    "INSERT INTO properties (id, name, normalized_name, document, type, status,"
                    " state_code, city, zip_code, address_line, version, created_at, updated_at)"
                    " VALUES (:id, 'Hotel', 'hotel', :document, 'hotel', 'active', 'PR',"
                    " 'Curitiba', '80000100', 'Rua A, 1', 1, :created_at, :created_at)"
                ),
                {"id": property_id, "document": document, "created_at": created_at},
            )

    command.upgrade(config, "head")

    with engine.connect() as connection:
        codes = dict(connection.execute(text("SELECT id, code FROM properties")).all())
        column = next(
            item for item in inspect(engine).get_columns("properties") if item["name"] == "code"
        )

    assert codes == {"p-a": "PRO-0001", "p-b": "PRO-0002", "p-c": "PRO-0003"}
    assert column["nullable"] is False


def test_MigrationDoCodigoNumeraOsSetoresExistentesNaOrdemDoCadastro(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Depois do ajuste, todo setor ja cadastrado tem codigo, sem repeticao (TASK-ORG-019)."""

    database_url = f"sqlite+pysqlite:///{tmp_path / 'org.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    command.upgrade(config, "20261020_org010a")
    engine = create_engine(database_url)
    with engine.begin() as connection:
        for sector_id, created_at in [
            ("s-b", "2026-10-02 10:00:00"),
            ("s-a", "2026-10-01 10:00:00"),
            ("s-c", "2026-10-03 10:00:00"),
        ]:
            connection.execute(
                text(
                    "INSERT INTO sectors (id, name, normalized_name, type, status, created_at,"
                    " updated_at, version)"
                    " VALUES (:id, :id, :id, 'operational', 'active', :created_at, :created_at, 1)"
                ),
                {"id": sector_id, "created_at": created_at},
            )

    command.upgrade(config, "head")

    with engine.connect() as connection:
        codes = dict(connection.execute(text("SELECT id, code FROM sectors")).all())
        column = next(
            item for item in inspect(engine).get_columns("sectors") if item["name"] == "code"
        )

    assert codes == {"s-a": "SET-0001", "s-b": "SET-0002", "s-c": "SET-0003"}
    assert column["nullable"] is False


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
