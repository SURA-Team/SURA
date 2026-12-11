"""As migrations criam as mesmas tabelas e colunas dos modelos SQLAlchemy."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from files_api.infrastructure.database import Base

SERVICE_ROOT = Path(__file__).resolve().parents[2]


def test_UpgradeHeadCriaAsTabelasDosModelosEDowngradeAsRemove(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'files.db'}"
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


def _config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Config, str]:
    database_url = f"sqlite+pysqlite:///{tmp_path / 'files.db'}"
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config, database_url


def test_Spec001aAlargaOTipoECriaOIndiceDosResponsaveis(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    config, database_url = _config(tmp_path, monkeypatch)

    command.upgrade(config, "20261209_spec001a")
    inspector = inspect(create_engine(database_url))
    columns = {column["name"]: column for column in inspector.get_columns("files")}
    indexes = {index["name"]: index for index in inspector.get_indexes("files")}

    # SPEC-001, R4: o tipo do DOCX tem 71 caracteres.
    assert columns["content_type"]["type"].length == 128
    assert indexes["ix_files_uploaders"]["column_names"] == [
        "status",
        "purpose",
        "uploaded_by_id",
        "uploaded_at",
    ]

    command.downgrade(config, "20261014_arq002a")
    inspector = inspect(create_engine(database_url))
    columns = {column["name"]: column for column in inspector.get_columns("files")}

    assert columns["content_type"]["type"].length == 32
    assert "ix_files_uploaders" not in {index["name"] for index in inspector.get_indexes("files")}


_INSERT_FILE = text(
    "INSERT INTO files (id, name, content_type, size_bytes, purpose, status, storage_key, "
    "uploaded_by_id, uploaded_at, updated_at, unlinked_at) VALUES (:id, NULL, 'image/jpeg', "
    "1, :purpose, 'released', :id, 'user-1', :now, :now, :now)"
)
_INSERT_LINK = text(
    "INSERT INTO file_links (file_id, resource_type, resource_id, linked_at) "
    "VALUES (:id, :resource_type, 'r-1', :now)"
)


def _purposes(database_url: str) -> dict[str, str]:
    with create_engine(database_url).connect() as connection:
        rows = connection.execute(text("SELECT id, purpose FROM files")).all()
    return dict(rows)


def test_Spec001bTrocaParaPropertyPhotoSoOsGeneralVinculadosAPropriedade(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # D1 da SPEC-001: a foto da propriedade ganha finalidade propria.
    config, database_url = _config(tmp_path, monkeypatch)
    command.upgrade(config, "20261209_spec001a")
    now = "2026-12-01 12:00:00"
    with create_engine(database_url).begin() as connection:
        for file_id, purpose in [
            ("foto-propriedade", "general"),
            ("biblioteca", "general"),
            ("perfil", "profilePhoto"),
            ("perfil-e-propriedade", "profilePhoto"),
        ]:
            connection.execute(_INSERT_FILE, {"id": file_id, "purpose": purpose, "now": now})
        connection.execute(
            _INSERT_LINK, {"id": "foto-propriedade", "resource_type": "property", "now": now}
        )
        connection.execute(
            _INSERT_LINK, {"id": "perfil", "resource_type": "userProfile", "now": now}
        )
        connection.execute(
            _INSERT_LINK,
            {"id": "perfil-e-propriedade", "resource_type": "property", "now": now},
        )

    command.upgrade(config, "20261209_spec001b")

    assert _purposes(database_url) == {
        "foto-propriedade": "propertyPhoto",
        "biblioteca": "general",
        "perfil": "profilePhoto",
        "perfil-e-propriedade": "profilePhoto",
    }

    command.downgrade(config, "20261209_spec001a")

    assert _purposes(database_url)["foto-propriedade"] == "general"


def test_ReversaoDa001bRecusaComAnexoDoChat(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # O codigo anterior a SPEC-001 nao le a finalidade `chatAttachment`.
    config, database_url = _config(tmp_path, monkeypatch)
    command.upgrade(config, "20261209_spec001b")
    with create_engine(database_url).begin() as connection:
        connection.execute(
            _INSERT_FILE, {"id": "anexo", "purpose": "chatAttachment", "now": "2026-12-01"}
        )

    with pytest.raises(RuntimeError, match="chatAttachment"):
        command.downgrade(config, "20261209_spec001a")

    assert _purposes(database_url) == {"anexo": "chatAttachment"}


def test_ReversaoDa001aRecusaComDocumento(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # `application/pdf` cabe em 32 caracteres, mas o codigo anterior nao o le.
    config, database_url = _config(tmp_path, monkeypatch)
    command.upgrade(config, "20261209_spec001a")
    with create_engine(database_url).begin() as connection:
        connection.execute(
            _INSERT_FILE, {"id": "documento", "purpose": "general", "now": "2026-12-01"}
        )
        connection.execute(
            text("UPDATE files SET content_type = 'application/pdf' WHERE id = 'documento'")
        )

    with pytest.raises(RuntimeError, match="documento ou audio"):
        command.downgrade(config, "20261014_arq002a")

    inspector = inspect(create_engine(database_url))
    assert "ix_files_uploaders" in {index["name"] for index in inspector.get_indexes("files")}
