"""Consulta de propriedades por identificador contra um PostgreSQL de verdade (SPEC-022).

`get_by_ids` atende `lookupPropertiesByIds`: devolve as encontradas em qualquer situacao.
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

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresPropertyRepository

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def repositorio(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresPropertyRepository]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield PostgresPropertyRepository(create_session_factory(engine))
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _property(number: int) -> Property:
    return Property(
        property_id=f"p-{number}",
        code=f"PRO-{number:04d}",
        data=PropertyData(
            name=f"Hotel {number}",
            document=f"1111111100011{number}",
            type=PropertyType.HOTEL,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Rua A, 1",
            managers=(PropertyManagerAssignment("user-10", primary=True, started_at=NOW),),
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def test_DevolveAsEncontradasEmQualquerSituacao(
    repositorio: PostgresPropertyRepository,
) -> None:
    repositorio.save(_property(1), NO_HISTORY)
    repositorio.save(_property(2).inactivate(NOW), NO_HISTORY)

    found = repositorio.get_by_ids(("p-2", "nao-existe", "p-1"))

    assert set(found) == {"p-1", "p-2"}
    assert found["p-2"].status is PropertyStatus.INACTIVE


def test_SemIdentificadoresNaoConsultaOBanco(repositorio: PostgresPropertyRepository) -> None:
    assert repositorio.get_by_ids(()) == {}
