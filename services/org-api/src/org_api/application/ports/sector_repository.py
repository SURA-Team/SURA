"""Port de persistencia de setores."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from org_api.domain.sector import Sector


@dataclass(frozen=True, slots=True)
class SectorPage:
    """Fatia paginada de setores e o total de itens da colecao."""

    items: tuple[Sector, ...]
    total_items: int


class SectorRepository(Protocol):
    """Contrato de persistencia dos setores.

    A listagem devolve so os setores ativos, em ordem de nome: sem o filtro `status`,
    os inativos nao sao devolvidos (`listSectors`, `RN-ORG-167` e `RN-ORG-168`). O
    filtro e a TASK-ORG-011.
    """

    def save(self, sector: Sector) -> None:
        """Grava o setor.

        Lanca SectorAlreadyExistsError quando o nome normalizado ja existe e
        PreconditionFailedError quando o setor gravado nao esta na versao anterior a do
        setor recebido, isto e, quando outra escrita aconteceu desde a leitura (ADR-017).
        """
        ...

    def get_by_id(self, sector_id: str) -> Sector | None: ...

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        """Procura o setor pelo nome sem caixa e sem acento (`RN-ORG-67`)."""
        ...

    def list_page(self, offset: int, limit: int) -> SectorPage: ...
