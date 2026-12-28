"""Port da contagem de usuarios e convites por setor e propriedade (TASK-USER-012).

As contagens pertencem ao Servico de Usuarios (ADR-001 e ADR-016), que as entrega em
`countSectorUserLinks` do contrato de Usuarios.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class SectorLinkCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem por setor e propriedade."""


@dataclass(frozen=True, slots=True)
class SectorLinkCount:
    """Usuarios com vinculo oficial e convites pendentes de um par setor e propriedade."""

    linked_users_count: int
    pending_invitations_count: int

    @property
    def blocks_removal(self) -> bool:
        """So os usuarios impedem a retirada do setor; os convites nao (ADR-052)."""

        return self.linked_users_count > 0


class SectorLinkCounter(Protocol):
    def count(
        self,
        sector_ids: Sequence[str],
        property_ids: Sequence[str],
    ) -> Mapping[tuple[str, str], SectorLinkCount]:
        """A contagem de cada par (setor, propriedade), lida na hora, sem cache.

        A contagem decide uma escrita (a retirada do setor), e por isso nao usa cache
        (decisao de Guilherme Fischer em 2026-10-22, na TASK-USER-012).

        Lanca SectorLinkCountUnavailableError quando a contagem nao pode ser obtida.
        """
        ...
