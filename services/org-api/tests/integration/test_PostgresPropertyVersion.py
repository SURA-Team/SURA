"""Versao da propriedade contra um PostgreSQL de verdade (TASK-ORG-002, ADR-017).

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from threading import Barrier

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from org_api.application.errors import PreconditionFailedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)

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


def _property() -> Property:
    return Property(
        property_id="p-1",
        code="PRO-0001",
        data=PropertyData(
            name="Hotel A",
            document="11111111000111",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_DuasEscritasSimultaneasAPartirDaMesmaVersaoSoUmaPassa(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    original = _property()
    repository.save(original, NO_HISTORY)
    barrier = Barrier(2)

    def write(city: str) -> str:
        barrier.wait()
        try:
            repository.save(original.with_data(replace(original.data, city=city)), NO_HISTORY)
        except PreconditionFailedError:
            return "412"
        return "ok"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, ["Londrina", "Maringa"]))

    assert sorted(results) == ["412", "ok"]
    assert repository.get_by_id("p-1").version == 2


def test_MigrationDaVersaoMarcaAsPropriedadesExistentesComAVersaoUm(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "20261005_org008a")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "insert into properties (id, name, document, type, status, state_code, city,"
                    " zip_code, address_line, created_at, updated_at) values ('p-old', 'Hotel',"
                    " '22222222000122', 'hotel', 'active', 'PR', 'Curitiba', '80000100', 'Rua A',"
                    " now(), now())"
                )
            )

        command.upgrade(_alembic(), "head")

        with engine.connect() as connection:
            version = connection.scalar(text("select version from properties where id = 'p-old'"))
        assert version == 1
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")
