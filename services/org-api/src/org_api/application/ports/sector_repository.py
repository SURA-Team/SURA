"""Port de persistencia de setores."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from org_api.domain.audit import AuditEvent
from org_api.domain.sector import Sector


@dataclass(frozen=True, slots=True)
class SectorPage:
    """Fatia paginada de setores e o total de itens da colecao."""

    items: tuple[Sector, ...]
    total_items: int


class SectorRepository(Protocol):
    """Contrato de persistencia dos setores.

    A listagem mostra primeiro os setores ativos e por ultimo os inativos
    (`RN-ORG-170`), em ordem de nome.
    """

    def save(self, sector: Sector, audit_event: AuditEvent | None = None) -> None:
        """Grava o setor e, quando informado, o evento de auditoria da alteracao.

        Os dois sao gravados juntos ou nenhum e gravado (ADR-008).
        """
        ...

    def get_by_id(self, sector_id: str) -> Sector | None: ...

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        """Procura o setor pelo nome sem caixa e sem acento (`RN-ORG-67`)."""
        ...

    def list_page(self, offset: int, limit: int) -> SectorPage: ...
