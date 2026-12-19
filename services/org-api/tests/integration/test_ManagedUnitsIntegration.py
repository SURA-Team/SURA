"""Consultas de `getUserManagedUnits` e `listPropertyDirectory` no PostgreSQL (T112)."""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import Engine

from org_api.application.files_structure_queries import FilesStructureQueries
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import (
    Property,
    PropertyData,
    PropertyStatus,
    PropertyType,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
    PostgresPropertyTypeSectorRepository,
)
from org_api.infrastructure.repositories.postgres_sector_repository import (
    PostgresSectorRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 6, 15, 30, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


def _property(property_id: str, document: str) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=f"Hotel {property_id}",
            document=document,
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=(PropertyManagerAssignment("dono", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    properties = PostgresPropertyRepository(create_session_factory(engine))
    properties.save(_property("p-1", "11111111000111"), NO_HISTORY)
    properties.save(_property("p-2", "22222222000122"), NO_HISTORY)
    with engine.begin() as connection:
        for sector_id in ("s-1", "s-2", "s-3"):
            connection.execute(
                text(
                    "insert into sectors"
                    " (id, code, name, normalized_name, type, status, created_at, updated_at,"
                    " version)"
                    " values (:id, :code, :id, :id, 'operational', 'active', now(), now(), 1)"
                ),
                {"id": sector_id, "code": f"SET-{sector_id}"},
            )
        _put_in_hotel_type(connection, "s-1", "s-2", "s-3")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")

def _put_in_hotel_type(connection, *sector_ids: str) -> None:
    """Os setores no tipo `hotel`: a troca confere de novo o setor no tipo (item 3 do QA)."""

    connection.execute(
        text(
            "insert into property_type_sector_versions (property_type, version)"
            " values ('hotel', 1) on conflict do nothing"
        )
    )
    for position, sector_id in enumerate(sector_ids):
        connection.execute(
            text(
                "insert into property_type_sectors (property_type, sector_id, position)"
                " values ('hotel', :sector_id, :position)"
            ),
            {"sector_id": sector_id, "position": position},
        )


def _manager(user_id: str, primary: bool = False, position: int = 0) -> SectorManager:
    return SectorManager(user_id, primary, position, NOW, "admin")


def _queries(banco: Engine) -> FilesStructureQueries:
    sessions = create_session_factory(banco)
    return FilesStructureQueries(
        properties=PostgresPropertyRepository(sessions),
        sectors=PostgresSectorRepository(sessions),
        type_sectors=PostgresPropertyTypeSectorRepository(sessions),
        sector_managers=PostgresPropertySectorManagerRepository(sessions),
    )


def test_ResponsabilidadesVemDasDuasTabelas(banco) -> None:
    PostgresPropertySectorManagerRepository(create_session_factory(banco)).replace(
        "p-2", "s-1", (_manager("dono", True),), 1, NO_HISTORY
    )

    units = _queries(banco).managed_units("dono")

    assert units.property_ids == ("p-1", "p-2")
    assert units.property_sectors == (("p-2", "s-1"),)
    assert _queries(banco).managed_units("ninguem").property_ids == ()


def test_DiretorioTrazAsPropriedadesComOsSetoresDoTipo(banco) -> None:
    directory = _queries(banco).property_directory()

    assert [item.prop.property_id for item in directory] == ["p-1", "p-2"]
    assert [s.sector_id for s in directory[0].sectors] == ["s-1", "s-2", "s-3"]
