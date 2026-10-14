"""Port de consulta dos setores existentes."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SectorRef:
    """Setor resumido, como em `SectorRef` do contrato."""

    sector_id: str
    name: str


class SectorCatalog(Protocol):
    """Informa quais setores existem. Os setores sao da TASK-ORG-009."""

    def find_by_ids(self, sector_ids: Sequence[str]) -> dict[str, SectorRef]:
        """Os setores encontrados, por identificador; o que nao existe nao aparece."""
        ...
