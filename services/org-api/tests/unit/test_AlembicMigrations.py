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


STATUS_MIGRATION = "20261202_org052a"
STATUS_MIGRATION_PARENT = "20261023_user017b"


def _insert_property(connection, property_id: str, document: str, code: str, status: str) -> None:
    connection.execute(
        text(
            "INSERT INTO properties (id, code, name, normalized_name, document, type, status,"
            " state_code, city, zip_code, address_line, version, created_at, updated_at)"
            " VALUES (:id, :code, 'Hotel', 'hotel', :document, 'hotel', :status, 'PR',"
            " 'Curitiba', '80000100', 'Rua A, 1', 3, '2026-10-01 10:00:00',"
            " '2026-10-01 10:00:00')"
        ),
        {"id": property_id, "code": code, "document": document, "status": status},
    )


def test_MigrationDaSituacaoPassaEmImplantacaoAAtivaSoUmaVez(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`implementation` vira `active` com a versao seguinte; `active` e `inactive` nao mudam,
    e rodar de novo nao muda nada (ADR-037, item 5; SPEC-005, historia 1, cenario 3)."""

    import logging

    from org_api.infrastructure.audit import structured_log_audit_trail

    # O `fileConfig` do Alembic desliga os loggers existentes; o teste devolve o de
    # auditoria como estava, para nao afetar os testes seguintes.
    audit_logger = logging.getLogger(structured_log_audit_trail.AUDIT_LOGGER_NAME)
    monkeypatch.setattr(audit_logger, "disabled", audit_logger.disabled)
    recorded = []
    monkeypatch.setattr(
        structured_log_audit_trail.StructuredLogAuditTrail,
        "record",
        lambda self, event: recorded.append(event),
    )
    database_url = f"sqlite+pysqlite:///{tmp_path / 'org.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    command.upgrade(config, STATUS_MIGRATION_PARENT)
    engine = create_engine(database_url)
    with engine.begin() as connection:
        _insert_property(connection, "p-impl", "11111111000111", "PRO-0001", "implementation")
        _insert_property(connection, "p-ativa", "22222222000122", "PRO-0002", "active")
        _insert_property(connection, "p-inativa", "33333333000133", "PRO-0003", "inactive")

    command.upgrade(config, "head")

    def _rows() -> dict[str, tuple[str, int, str]]:
        with engine.connect() as connection:
            return {
                row.id: (row.status, row.version, str(row.updated_at))
                for row in connection.execute(
                    text("SELECT id, status, version, updated_at FROM properties")
                )
            }

    after_first = _rows()
    assert after_first["p-impl"][:2] == ("active", 4)
    assert after_first["p-impl"][2] != "2026-10-01 10:00:00"
    assert after_first["p-ativa"] == ("active", 3, "2026-10-01 10:00:00")
    assert after_first["p-inativa"] == ("inactive", 3, "2026-10-01 10:00:00")
    assert [(event.action.value, event.resource_id) for event in recorded] == [
        ("PropertyUpdated", "p-impl")
    ]
    assert recorded[0].user_id is None
    assert recorded[0].metadata == {
        "origin": "ADR-037",
        "changes": {"status": {"from": "implementation", "to": "active"}},
    }

    # O downgrade nao reverte (ADR-037): a segunda execucao nao acha nada a migrar.
    command.downgrade(config, STATUS_MIGRATION_PARENT)
    command.upgrade(config, "head")

    assert _rows() == after_first
    assert len(recorded) == 1
