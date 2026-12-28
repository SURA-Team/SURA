"""Port da contagem de colaboradores por setor, base do `collaboratorsCount` (TASK-ORG-026).

A contagem pertence ao Servico de Usuarios (ADR-001 e ADR-016) e vem de
`countSectorUserLinks`, do contrato de Usuarios.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Protocol


class SectorCollaboratorCountUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu a contagem de colaboradores por setor."""


class SectorCollaboratorCounter(Protocol):
    def count_by_sector(self, sector_ids: Sequence[str]) -> Mapping[str, int]:
        """Colaboradores de cada setor, somados em todas as propriedades.

        Colaborador e o usuario com vinculo oficial vigente no setor e na propriedade, no
        criterio de `linkedUsersCount` de `countSectorUserLinks`. Convites pendentes nao
        contam. Devolve um valor para cada setor pedido.

        Lanca SectorCollaboratorCountUnavailableError quando a contagem nao pode ser obtida.
        """
        ...
