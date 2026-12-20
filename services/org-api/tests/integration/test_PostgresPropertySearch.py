"""Busca e filtros da listagem de propriedades contra um PostgreSQL de verdade (TASK-ORG-011).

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

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.search_text import document_digits, normalize_search_text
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


def _names(repository: PostgresPropertyRepository, **query: object) -> list[str]:
    return [prop.data.name for prop in repository.list_page(property_query(**query)).items]


def _search(text: str) -> dict[str, object]:
    return {"search_text": normalize_search_text(text), "document_digits": document_digits(text)}


def test_BuscaPorNomeIgnoraCaixaEAcentoNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "Hotel São João", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel Praia", "22222222000122"), NO_HISTORY)

    assert _names(repository, **_search("SAO JOAO")) == ["Hotel São João"]
    assert _names(repository, **_search("são joão")) == ["Hotel São João"]


def test_BuscaPorCnpjIgnoraAMascaraNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel B", "22222222000122"), NO_HISTORY)

    assert _names(repository, **_search("11.111.111/0001-11")) == ["Hotel A"]
    assert _names(repository, **_search("22222222000122")) == ["Hotel B"]


def test_BuscaTrataPorcentoComoTextoNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "Hotel 50% Praia", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel Centro", "22222222000122"), NO_HISTORY)

    assert _names(repository, **_search("%")) == ["Hotel 50% Praia"]


def test_FiltrosDeSituacaoTipoERegiaoNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel B", "22222222000122", status=PropertyStatus.INACTIVE), NO_HISTORY)
    repository.save(
        _property("p-3", "Sede C", "33333333000133", "SP", property_type=PropertyType.HEADQUARTERS), NO_HISTORY
    )

    assert _names(repository) == ["Hotel A", "Sede C"]
    assert _names(repository, status=PropertyStatus.INACTIVE) == ["Hotel B"]
    assert _names(repository, property_type=PropertyType.HEADQUARTERS) == ["Sede C"]
    assert _names(repository, state_codes=("SP", "RJ")) == ["Sede C"]


def test_OrdenacaoEPaginacaoNoBanco(banco) -> None:
    repository = PostgresPropertyRepository(create_session_factory(banco))
    for index, name in enumerate(["Hotel B", "Hotel A", "Hotel C"], start=1):
        repository.save(_property(f"p-{index}", name, f"{index:014d}"), NO_HISTORY)

    page = repository.list_page(property_query(descending=True, offset=1, limit=1))

    assert [prop.data.name for prop in page.items] == ["Hotel B"]
    assert page.total_items == 3


def test_AlcanceDoEscopoNaPaginaENoTotalNoBanco(banco) -> None:
    # SPEC-020, D4: o alcance e uma condicao da consulta, igual na pagina e no total.
    repository = PostgresPropertyRepository(create_session_factory(banco))
    repository.save(_property("p-1", "Hotel A", "11111111000111"), NO_HISTORY)
    repository.save(_property("p-2", "Hotel B", "22222222000122"), NO_HISTORY)

    page = repository.list_page(property_query(property_ids=("p-1",), limit=1))

    assert [prop.property_id for prop in page.items] == ["p-1"]
    assert page.total_items == 1
    assert _names(repository, property_ids=("p-1",), search_text="hotel b") == []
