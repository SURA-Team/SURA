"""Nome normalizado da propriedade contra um PostgreSQL de verdade (TASK-ORG-011).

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
from sqlalchemy import text

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 10, 15, 12, 0, tzinfo=UTC)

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


def _property(name: str) -> Property:
    return Property(
        property_id="p-1",
        code="PRO-0001",
        data=PropertyData(
            name=name,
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


def test_GravarPropriedadeGuardaONomeSemCaixaENemAcento(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))

    repository.save(_property("Hotel São João"), NO_HISTORY)

    with banco.connect() as connection:
        stored = connection.execute(text("SELECT normalized_name FROM properties")).scalar_one()
    assert stored == "hotel sao joao"


def test_MigrationPreencheONomeNormalizadoDasPropriedadesQueJaExistem(banco) -> None:
    config = _alembic()
    command.downgrade(config, "20261014_org004a")
    with banco.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO properties (id, name, document, type, status, state_code, city,"
                " zip_code, address_line, version, created_at, updated_at) VALUES"
                " ('p-9', 'Hotel Ação  Grande', '22222222000122', 'hotel', 'active', 'PR',"
                " 'Curitiba', '80000100', 'Rua B, 2', 1, now(), now())"
            )
        )

    command.upgrade(config, "head")

    with banco.connect() as connection:
        stored = connection.execute(
            text("SELECT normalized_name FROM properties WHERE id = 'p-9'")
        ).scalar_one()
    assert stored == "hotel acao grande"
