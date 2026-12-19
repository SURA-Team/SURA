"""Busca e filtros da listagem de setores contra um PostgreSQL de verdade (TASK-ORG-011).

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
from sector_query_support import sector_query

from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.search_text import normalize_search_text
from org_api.domain.sector import Sector, SectorStatus, SectorType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresSectorRepository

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


def _sector(
    sector_id: str,
    name: str,
    sector_type: SectorType = SectorType.OPERATIONAL,
    inactive: bool = False,
) -> Sector:
    sector = Sector.new(sector_id, name, sector_type, NOW, code=f"SET-{sector_id}")

    return sector.inactivated(NOW) if inactive else sector


def _names(repository: PostgresSectorRepository, **query: object) -> list[str]:
    return [sector.name for sector in repository.list_page(sector_query(**query)).items]


def test_BuscaPorNomeIgnoraCaixaEAcentoNoBanco(banco) -> None:
    repository = PostgresSectorRepository(create_session_factory(banco))
    repository.save(_sector("s-1", "Recepção"), NO_HISTORY)
    repository.save(_sector("s-2", "Governança"), NO_HISTORY)

    assert _names(repository, search_text=normalize_search_text("RECEPCAO")) == ["Recepção"]


def test_BuscaTrataPorcentoComoTextoNoBanco(banco) -> None:
    repository = PostgresSectorRepository(create_session_factory(banco))
    repository.save(_sector("s-1", "TI 100%"), NO_HISTORY)
    repository.save(_sector("s-2", "Recepção"), NO_HISTORY)

    assert _names(repository, search_text="%") == ["TI 100%"]


def test_FiltrosDeSituacaoETipoNoBanco(banco) -> None:
    repository = PostgresSectorRepository(create_session_factory(banco))
    repository.save(_sector("s-1", "Recepção"), NO_HISTORY)
    repository.save(_sector("s-2", "Cozinha", inactive=True), NO_HISTORY)
    repository.save(_sector("s-3", "Financeiro", SectorType.ADMINISTRATIVE), NO_HISTORY)

    assert _names(repository) == ["Financeiro", "Recepção"]
    assert _names(repository, statuses=frozenset({SectorStatus.INACTIVE})) == ["Cozinha"]
    assert _names(repository, sector_type=SectorType.ADMINISTRATIVE) == ["Financeiro"]
    assert _names(repository, sector_ids=("s-1",)) == ["Recepção"]


def test_OrdenacaoEPaginacaoNoBanco(banco) -> None:
    repository = PostgresSectorRepository(create_session_factory(banco))
    for index, name in enumerate(["Cozinha", "Almoxarifado", "Recepção"], start=1):
        repository.save(_sector(f"s-{index}", name), NO_HISTORY)

    page = repository.list_page(sector_query(descending=True, offset=1, limit=1))

    assert [sector.name for sector in page.items] == ["Cozinha"]
    assert page.total_items == 3


def test_SemFiltroDeSituacaoAtivosEInativosNoBanco(banco) -> None:
    """`status=all` chega ao repositorio como conjunto vazio (SPEC-006, D1)."""

    repository = PostgresSectorRepository(create_session_factory(banco))
    repository.save(_sector("s-1", "Recepção"), NO_HISTORY)
    repository.save(_sector("s-2", "Cozinha", inactive=True), NO_HISTORY)

    page = repository.list_page(sector_query(statuses=frozenset()))

    assert [sector.name for sector in page.items] == ["Cozinha", "Recepção"]
    assert page.total_items == 2


def test_PresencaComTodasAsSituacoesConsideraSoOsSetoresDoTipoNoBanco(banco) -> None:
    """`presence` chega como os setores do tipo; o total e o do resultado filtrado (D3)."""

    repository = PostgresSectorRepository(create_session_factory(banco))
    repository.save(_sector("s-1", "Recepção"), NO_HISTORY)
    repository.save(_sector("s-2", "Cozinha", inactive=True), NO_HISTORY)
    repository.save(_sector("s-3", "Financeiro", SectorType.ADMINISTRATIVE), NO_HISTORY)

    page = repository.list_page(
        sector_query(statuses=frozenset(), sector_ids=("s-1", "s-2"), limit=1)
    )

    assert [sector.name for sector in page.items] == ["Cozinha"]
    assert page.total_items == 2
