"""Port da contagem de usuarios e convites por setor, por cargo ou por ambos (SPEC-010, D4).

As contagens pertencem ao Servico de Usuarios (ADR-001 e ADR-016), que as entrega em
`countStructureUserLinks` do contrato de Usuarios, em todas as propriedades.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class StructureLinkCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem por setor ou por cargo."""


@dataclass(frozen=True, slots=True)
class StructureLinkCount:
    """Usuarios com vinculo oficial e convites pendentes de um setor ou de um cargo."""

    linked_users_count: int
    pending_invitations_count: int


class StructureLinkCounter(Protocol):
    """Contagens lidas na hora, sem cache, porque decidem uma escrita.

    Os dois metodos lancam StructureLinkCountUnavailableError quando a contagem nao pode
    ser obtida.
    """

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        """A contagem do setor, em todas as propriedades e cargos."""
        ...

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> Mapping[str, StructureLinkCount]:
        """A contagem de cada cargo, em todos os setores ou so em `sector_id`."""
        ...
