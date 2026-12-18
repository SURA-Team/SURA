"""Situacao "Todas" (`status=all`) na listagem de propriedades no PostgreSQL (SPEC-019, L2 e L8).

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
from property_query_support import property_query

from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.status_filter import StatusFilter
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


def _property(
    property_id: str,
    name: str,
    document: str,
    state_code: str = "PR",
    status: PropertyStatus = PropertyStatus.ACTIVE,
    property_type: PropertyType = PropertyType.HOTEL,
) -> Property:
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id}",
        data=PropertyData(
            name=name,
            document=document,
            type=property_type,
            status=status,
            state_code=state_code,
            city="Cidade",
            zip_code="80000100",
            address_line="Rua A, 1",
        ),
        created_at=NOW,
        updated_at=NOW,
    )


def _seed(repository: PostgresPropertyRepository) -> None:
    names = ["Hotel E", "Hotel A", "Hotel D", "Hotel B", "Hotel C"]
    for index, name in enumerate(names, start=1):
        status = PropertyStatus.INACTIVE if index in (2, 4) else PropertyStatus.ACTIVE
        repository.save(_property(f"p-{index}", name, f"{index:014d}", status=status))


def test_StatusAllEmMaisDeUmaPaginaMantemTotalEOrdem(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    _seed(repository)

    names: list[str] = []
    for offset in (0, 2, 4):
        page = repository.list_page(property_query(status=StatusFilter.ALL, offset=offset, limit=2))
        assert page.total_items == 5
        names.extend(prop.data.name for prop in page.items)

    assert names == ["Hotel A", "Hotel B", "Hotel C", "Hotel D", "Hotel E"]


def test_CadaValorDeSituacaoNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    _seed(repository)

    def names(status: StatusFilter | None) -> list[str]:
        return [p.data.name for p in repository.list_page(property_query(status=status)).items]

    assert names(None) == ["Hotel C", "Hotel D", "Hotel E"]
    assert names(StatusFilter.ACTIVE) == ["Hotel C", "Hotel D", "Hotel E"]
    assert names(StatusFilter.INACTIVE) == ["Hotel A", "Hotel B"]


def test_StatusAllComEscopoProperty(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    _seed(repository)

    page = repository.list_page(
        property_query(status=StatusFilter.ALL, property_ids=("p-2",))
    )

    assert [prop.data.name for prop in page.items] == ["Hotel A"]
    assert page.total_items == 1
