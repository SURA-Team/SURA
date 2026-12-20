"""Catalogo de setores sobre o cadastro de setores (TASK-ORG-015)."""

from __future__ import annotations

from datetime import UTC, datetime

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.sector_catalog import SectorRef
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import (
    InMemorySectorRepository,
    RepositorySectorCatalog,
)

NOW = datetime(2026, 10, 20, 12, 0, tzinfo=UTC)


def _sector(sector_id: str, name: str) -> Sector:
    return Sector.new(sector_id=sector_id, name=name, sector_type=SectorType.OPERATIONAL, created_at=NOW, code=f"SET-{sector_id}")


def test_DevolveOsSetoresCadastrados() -> None:
    catalog = RepositorySectorCatalog(
        InMemorySectorRepository([_sector("a", "Recepção"), _sector("b", "Financeiro")])
    )

    assert catalog.find_by_ids(["b", "a"]) == {
        "a": SectorRef("a", "Recepção"),
        "b": SectorRef("b", "Financeiro"),
    }


def test_SetorInexistenteNaoAparece() -> None:
    catalog = RepositorySectorCatalog(InMemorySectorRepository([_sector("a", "Recepção")]))

    assert catalog.find_by_ids(["a", "nao-existe"]) == {"a": SectorRef("a", "Recepção")}


def test_SetorInativoApareceMarcadoComoInativo() -> None:
    """A resposta do vinculo mostra o setor inativo; quem o recusa e o servico."""

    repository = InMemorySectorRepository([_sector("a", "Recepção")])
    repository.save(repository.get_by_id("a").inactivated(NOW), NO_HISTORY)  # type: ignore[union-attr]

    assert RepositorySectorCatalog(repository).find_by_ids(["a"]) == {
        "a": SectorRef("a", "Recepção", active=False)
    }


def test_IdentificadorRepetidoEConsultadoUmaVez() -> None:
    catalog = RepositorySectorCatalog(InMemorySectorRepository([_sector("a", "Recepção")]))

    assert catalog.find_by_ids(["a", "a"]) == {"a": SectorRef("a", "Recepção")}
