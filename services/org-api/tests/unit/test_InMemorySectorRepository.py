from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sector_query_support import sector_query

from org_api.application.errors import PreconditionFailedError
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.sector import Sector, SectorStatus, SectorType
from org_api.infrastructure.repositories import InMemorySectorRepository

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _sector(sector_id: str, name: str, status: SectorStatus = SectorStatus.ACTIVE) -> Sector:
    return replace(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}"), status=status)



def test_SaveEGetByIdDevolvemOSetor() -> None:
    repository = InMemorySectorRepository()
    sector = _sector("s-1", "Recepção")

    repository.save(sector, NO_HISTORY)

    assert repository.get_by_id("s-1") == sector
    assert repository.get_by_id("s-2") is None


def test_GetByNormalizedNameEncontraSemCaixaESemAcento() -> None:
    sector = _sector("s-1", "Recepção")
    repository = InMemorySectorRepository([sector])

    assert repository.get_by_normalized_name("recepcao") == sector
    assert repository.get_by_normalized_name("reservas") is None


def test_ListPageOmiteInativosEOrdenaPeloNomeNormalizado() -> None:
    repository = InMemorySectorRepository(
        [
            _sector("s-1", "Reservas"),
            _sector("s-2", "Alimentos", SectorStatus.INACTIVE),
            _sector("s-3", "Ânimo"),
            _sector("s-4", "governança"),
        ]
    )

    page = repository.list_page(sector_query())

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4", "s-1"]
    assert page.total_items == 3


def test_ListPageRespeitaOffsetELimit() -> None:
    repository = InMemorySectorRepository(
        [_sector(f"s-{index}", f"Setor {index}") for index in range(5)]
    )

    page = repository.list_page(sector_query(offset=2, limit=2))

    assert [sector.sector_id for sector in page.items] == ["s-2", "s-3"]
    assert page.total_items == 5



def test_SaveDeVersaoSeguinteSubstituiOSetor() -> None:
    repository = InMemorySectorRepository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector, NO_HISTORY)

    edited = sector.edited("Recepção e Concierge", SectorType.SUPPORT, NOW)
    repository.save(edited, NO_HISTORY)

    assert repository.get_by_id("s-1") == edited


def test_SaveDeVersaoDesatualizadaLancaPreconditionFailed() -> None:
    repository = InMemorySectorRepository()
    sector = _sector("s-1", "Recepção")
    repository.save(sector, NO_HISTORY)
    repository.save(sector.edited("Reservas", SectorType.OPERATIONAL, NOW), NO_HISTORY)

    with pytest.raises(PreconditionFailedError):
        repository.save(sector.edited("Governança", SectorType.OPERATIONAL, NOW), NO_HISTORY)

    stored = repository.get_by_id("s-1")
    assert stored is not None
    assert stored.name == "Reservas"


def test_AInativacaoNaoGravaQuandoAVerificacaoRecusa() -> None:
    """TASK-ORG-015: `before_commit` roda antes da gravacao e, se lancar, nada muda."""

    sector = _sector("s-1", "Recepção")
    repository = InMemorySectorRepository([sector])

    def recusar() -> None:
        raise RuntimeError("vinculado")

    with pytest.raises(RuntimeError):
        repository.inactivate(sector.inactivated(NOW), NO_HISTORY, before_commit=recusar)

    assert repository.get_by_id("s-1") == sector
