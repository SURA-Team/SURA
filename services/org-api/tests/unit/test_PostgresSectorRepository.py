"""Repositorio SQL de setores, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sector_query_support import sector_query
from sqlalchemy.pool import StaticPool

from org_api.application.errors import PreconditionFailedError, SectorAlreadyExistsError
from org_api.application.history_recorder import NO_HISTORY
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
    return replace(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"), status=status)



def test_SectorModelMapeiaDominioParaModeloEModeloParaDominio() -> None:
    sector = _sector("s-1", "Recepção")

    model = SectorModel.create(sector)

    assert model.normalized_name == "recepcao"
    assert model.to_domain() == sector


def test_PresencaNaoEGravadaNoSetor() -> None:
    sector = replace(
        _sector("s-1", "Recepção"),
        presence=(SectorPresence.HOTELS, SectorPresence.HEADQUARTERS),
    )

    model = SectorModel.create(sector)

    assert not hasattr(model, "presence")
    assert "presence" not in SectorModel.__table__.columns
    assert model.to_domain().presence == ()


def test_PresencaNaoSobreviveAoRoundTripPeloRepositorio() -> None:
    repository = _repository()
    repository.save(
        replace(_sector("s-1", "Recepção"), presence=(SectorPresence.HOTELS,)), NO_HISTORY,
    )

    assert repository.get_by_id("s-1").presence == ()



def test_GetByNormalizedNameEncontraSemCaixaESemAcento() -> None:
    repository = _repository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector, NO_HISTORY)

    assert repository.get_by_normalized_name("recepcao") == sector
    assert repository.get_by_normalized_name("reservas") is None


def test_SaveComNomeNormalizadoRepetidoLancaSectorAlreadyExists() -> None:
    repository = _repository()
    repository.save(_sector("s-1", "Recepção"), NO_HISTORY)

    with pytest.raises(SectorAlreadyExistsError):
        repository.save(_sector("s-2", "RECEPCAO"), NO_HISTORY)

    assert repository.get_by_id("s-2") is None


def test_ListPageOmiteInativosEOrdenaPeloNomeNormalizado() -> None:
    repository = _repository()
    repository.save(_sector("s-1", "Reservas"), NO_HISTORY)
    repository.save(_sector("s-2", "Alimentos", SectorStatus.INACTIVE), NO_HISTORY)
    repository.save(_sector("s-3", "Ânimo"), NO_HISTORY)
    repository.save(_sector("s-4", "governança"), NO_HISTORY)

    page = repository.list_page(sector_query(limit=2))

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4"]
    assert page.total_items == 3

    page = repository.list_page(sector_query())

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4", "s-1"]
    assert page.total_items == 3


def test_SaveDeVersaoSeguinteGravaAVersao() -> None:
    repository = _repository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector, NO_HISTORY)

    repository.save(sector.edited("Recepção e Concierge", SectorType.SUPPORT, NOW), NO_HISTORY)

    stored = repository.get_by_id("s-1")
    assert stored is not None
    assert (stored.name, stored.type, stored.version) == (
        "Recepção e Concierge",
        SectorType.SUPPORT,
        2,
    )


def test_SaveDeVersaoDesatualizadaLancaPreconditionFailedSemGravar() -> None:
    repository = _repository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector, NO_HISTORY)
    repository.save(sector.edited("Reservas", SectorType.OPERATIONAL, NOW), NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.save(sector.inactivated(NOW), NO_HISTORY)

    stored = repository.get_by_id("s-1")
    assert stored is not None
    assert (stored.name, stored.status, stored.version) == ("Reservas", SectorStatus.ACTIVE, 2)


def test_GetByIdsDevolveSoOsSetoresEncontradosAtivosOuInativos() -> None:
    """TASK-ORG-015: base do catalogo de setores do vinculo por tipo."""

    repository = _repository()
    repository.save(_sector("a", "Recepção"), NO_HISTORY)
    repository.save(_sector("b", "Financeiro", SectorStatus.INACTIVE), NO_HISTORY)

    found = repository.get_by_ids(("a", "b", "nao-existe"))

    assert set(found) == {"a", "b"}
    assert found["b"].status is SectorStatus.INACTIVE
    assert repository.get_by_ids(()) == {}
