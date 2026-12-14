"""Estrutura ativa (`getActiveStructureTree`) contra um PostgreSQL de verdade (SPEC-019, T004).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from org_api.application.active_structure_tree_queries import ActiveStructureTreeQueries
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _property(property_id: str, name: str, property_type: PropertyType) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=name,
            document=f"{property_id[-1]:0>14}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_EstruturaAtivaNoBanco(banco) -> None:
    session_factory = create_session_factory(banco)
    properties = PostgresPropertyRepository(session_factory)
    sectors = PostgresSectorRepository(session_factory)
    job_titles = PostgresJobTitleRepository(session_factory)
    type_sectors = PostgresPropertyTypeSectorRepository(session_factory)
    sector_job_titles = PostgresSectorJobTitleRepository(session_factory)

    properties.save(_property("p-1", "Sede", PropertyType.HEADQUARTERS))
    properties.save(_property("p-2", "Hotel Batel", PropertyType.HOTEL))
    properties.save(_property("p-3", "Hotel Antigo", PropertyType.HOTEL).inactivate(NOW))

    for sector_id, name in [("s-rec", "Recepção"), ("s-gov", "Governança"), ("s-lav", "Lavanderia")]:
        sectors.save(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"))

    for number, (job_title_id, name) in enumerate(
        [("c-ger", "Gerente"), ("c-rec", "Recepcionista"), ("c-chefe", "Chefe antigo"), ("c-cam", "Camareira"), ("c-man", "Manobrista")],
        start=1,
    ):
        job_titles.save(JobTitle.new(job_title_id, f"CAR-{number:04d}", JobTitleData(name=name), NOW))
    job_titles.update_parent("c-rec", "c-ger", NOW)
    job_titles.update_parent("c-cam", "c-chefe", NOW)

    type_sectors.replace(PropertyType.HOTEL, ("s-rec", "s-lav", "s-gov"), expected_version=1)
    sector_job_titles.replace("s-rec", ("c-rec", "c-man"), expected_version=1)
    sector_job_titles.replace("s-gov", ("c-cam",), expected_version=1)

    sectors.save(sectors.get_by_id("s-lav").inactivated(NOW))
    job_titles.save(job_titles.get_by_id("c-man").inactivate(NOW))
    job_titles.save(job_titles.get_by_id("c-chefe").inactivate(NOW))

    tree = ActiveStructureTreeQueries(
        properties=properties,
        property_type_sectors=type_sectors,
        sectors=sectors,
        sector_job_titles=sector_job_titles,
        job_titles=job_titles,
    ).get()

    assert [(item.id, item.type) for item in tree.properties] == [
        ("p-2", PropertyType.HOTEL),
        ("p-1", PropertyType.HEADQUARTERS),
    ]
    assert {item.type: item.sector_ids for item in tree.property_type_sectors} == {
        PropertyType.HOTEL: ("s-gov", "s-rec"),
        PropertyType.HEADQUARTERS: (),
    }
    assert [(item.id, item.job_title_ids) for item in tree.sectors] == [
        ("s-gov", ("c-cam",)),
        ("s-rec", ("c-rec",)),
    ]
    assert [(item.id, item.parent_job_title_id) for item in tree.job_titles] == [
        ("c-cam", None),
        ("c-ger", None),
        ("c-rec", "c-ger"),
    ]
