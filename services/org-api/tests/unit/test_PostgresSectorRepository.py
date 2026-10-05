"""Repositorio SQL de setores, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from sqlalchemy.pool import StaticPool

from org_api.application.errors import SectorAlreadyExistsError
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.sector import Sector, SectorPresence, SectorStatus, SectorType
from org_api.infrastructure.database import (
    Base,
    SectorModel,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresAuditRepository,
    PostgresSectorRepository,
    postgres_sector_repository,
)

NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


def _repositories() -> tuple[PostgresSectorRepository, PostgresAuditRepository]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    return PostgresSectorRepository(session_factory), PostgresAuditRepository(session_factory)


def _sector(sector_id: str, name: str, status: SectorStatus = SectorStatus.ACTIVE) -> Sector:
    return replace(Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW), status=status)


def _event(event_id: str = "audit-1", resource_id: str = "s-1") -> AuditEvent:
    return AuditEvent(
        event_id=event_id,
        action=AuditAction.SECTOR_CREATED,
        resource_type="sector",
        resource_id=resource_id,
        user_id="user-1",
        correlation_id="corr-1",
        created_at=NOW,
    )


def test_SectorModelMapeiaDominioParaModeloEModeloParaDominio() -> None:
    sector = replace(
        _sector("s-1", "Recepção"),
        presence=(SectorPresence.HOTELS, SectorPresence.HEADQUARTERS),
    )

    model = SectorModel.create(sector)

    assert model.normalized_name == "recepcao"
    assert model.to_domain() == sector


def test_SaveGravaOSetorEOEventoDeAuditoriaJuntos() -> None:
    repository, audit = _repositories()
    sector = _sector("s-1", "Recepção")

    repository.save(sector, _event())

    assert repository.get_by_id("s-1") == sector
    assert [event.resource_id for event in audit.list_events()] == ["s-1"]


def test_GetByNormalizedNameEncontraSemCaixaESemAcento() -> None:
    repository, _ = _repositories()
    sector = _sector("s-1", "Recepção")
    repository.save(sector)

    assert repository.get_by_normalized_name("recepcao") == sector
    assert repository.get_by_normalized_name("reservas") is None


def test_SaveComNomeNormalizadoRepetidoLancaSectorAlreadyExists() -> None:
    repository, _ = _repositories()
    repository.save(_sector("s-1", "Recepção"))

    with pytest.raises(SectorAlreadyExistsError):
        repository.save(_sector("s-2", "RECEPCAO"))

    assert repository.get_by_id("s-2") is None


def test_FalhaAoGravarAAuditoriaDesfazAGravacaoDoSetor(monkeypatch: pytest.MonkeyPatch) -> None:
    repository, audit = _repositories()

    def falhar(event: AuditEvent) -> object:
        raise RuntimeError("falha simulada na gravacao da auditoria")

    monkeypatch.setattr(postgres_sector_repository, "safe_audit_event_model", falhar)

    with pytest.raises(RuntimeError):
        repository.save(_sector("s-1", "Recepção"), _event())

    assert repository.get_by_id("s-1") is None
    assert audit.list_events() == []


def test_ListPageMostraInativosPorUltimoEOrdenaPeloNomeNormalizado() -> None:
    repository, _ = _repositories()
    repository.save(_sector("s-1", "Reservas"))
    repository.save(_sector("s-2", "Alimentos", SectorStatus.INACTIVE))
    repository.save(_sector("s-3", "Ânimo"))
    repository.save(_sector("s-4", "governança"))

    page = repository.list_page(offset=0, limit=3)

    assert [sector.sector_id for sector in page.items] == ["s-3", "s-4", "s-1"]
    assert page.total_items == 4
