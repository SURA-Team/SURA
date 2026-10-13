"""Repositorio SQL de setores, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import SectorAlreadyExistsError
from org_api.domain.sector import Sector, SectorPresence, SectorStatus, SectorType
from org_api.infrastructure.database import (
    Base,
    SectorModel,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import PostgresSectorRepository

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _repository() -> PostgresSectorRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    return PostgresSectorRepository(session_factory)


def _sector(sector_id: str, name: str, status: SectorStatus = SectorStatus.ACTIVE) -> Sector:
    return replace(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW), status=status)



def test_SectorModelMapeiaDominioParaModeloEModeloParaDominio() -> None:
    sector = replace(
        _sector("s-1", "Recepção"),
        presence=(SectorPresence.HOTELS, SectorPresence.HEADQUARTERS),
    )

    model = SectorModel.create(sector)

    assert model.normalized_name == "recepcao"
    assert model.to_domain() == sector



def test_GetByNormalizedNameEncontraSemCaixaESemAcento() -> None:
    repository = _repository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector)

    assert repository.get_by_normalized_name("recepcao") == sector
    assert repository.get_by_normalized_name("reservas") is None


def test_SaveComNomeNormalizadoRepetidoLancaSectorAlreadyExists() -> None:
    repository = _repository()
    repository.save(_sector("s-1", "Recepção"))

    with pytest.raises(SectorAlreadyExistsError):
        repository.save(_sector("s-2", "RECEPCAO"))

    assert repository.get_by_id("s-2") is None


def test_ListPageMostraInativosPorUltimoEOrdenaPeloNomeNormalizado() -> None:
    repository = _repository()
    repository.save(_sector("s-1", "Reservas"))
    repository.save(_sector("s-2", "Alimentos", SectorStatus.INACTIVE))
    repository.save(_sector("s-3", "Ânimo"))
    repository.save(_sector("s-4", "governança"))

    page = repository.list_page(offset=0, limit=3)

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4", "s-1"]
    assert page.total_items == 4
