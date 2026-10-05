from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest

from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.sector import Sector, SectorStatus, SectorType
from org_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemorySectorRepository,
)

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _sector(sector_id: str, name: str, status: SectorStatus = SectorStatus.ACTIVE) -> Sector:
    return replace(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW), status=status)


def _event() -> AuditEvent:
    return AuditEvent(
        event_id="audit-1",
        action=AuditAction.SECTOR_CREATED,
        resource_type="sector",
        resource_id="s-1",
        user_id="user-1",
        correlation_id=None,
    )


def test_SaveEGetByIdDevolvemOSetor() -> None:
    repository = InMemorySectorRepository()
    sector = _sector("s-1", "Recepção")

    repository.save(sector)

    assert repository.get_by_id("s-1") == sector
    assert repository.get_by_id("s-2") is None


def test_GetByNormalizedNameEncontraSemCaixaESemAcento() -> None:
    sector = _sector("s-1", "Recepção")
    repository = InMemorySectorRepository([sector])

    assert repository.get_by_normalized_name("recepcao") == sector
    assert repository.get_by_normalized_name("reservas") is None


def test_ListPageMostraInativosPorUltimoEOrdenaPeloNomeNormalizado() -> None:
    repository = InMemorySectorRepository(
        [
            _sector("s-1", "Reservas"),
            _sector("s-2", "Alimentos", SectorStatus.INACTIVE),
            _sector("s-3", "Ânimo"),
            _sector("s-4", "governança"),
        ]
    )

    page = repository.list_page(offset=0, limit=10)

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4", "s-1", "s-2"]
    assert page.total_items == 4


def test_ListPageRespeitaOffsetELimit() -> None:
    repository = InMemorySectorRepository(
        [_sector(f"s-{index}", f"Setor {index}") for index in range(5)]
    )

    page = repository.list_page(offset=2, limit=2)

    assert [sector.sector_id for sector in page.items] == ["s-2", "s-3"]
    assert page.total_items == 5


def test_SaveComEventoGravaNaAuditoria() -> None:
    audit = InMemoryAuditRepository()
    repository = InMemorySectorRepository(audit_repository=audit)

    repository.save(_sector("s-1", "Recepção"), _event())

    assert [event.event_id for event in audit.list_events()] == ["audit-1"]


def test_SaveComEventoSemAuditoriaConfiguradaNaoGravaOSetor() -> None:
    repository = InMemorySectorRepository()

    with pytest.raises(ValueError):
        repository.save(_sector("s-1", "Recepção"), _event())

    assert repository.get_by_id("s-1") is None
