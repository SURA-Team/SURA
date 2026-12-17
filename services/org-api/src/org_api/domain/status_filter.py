"""Filtro de situacao das listas de Estrutura Organizacional (`StatusFilter` do contrato).

`all` e um valor de filtro, e nao uma situacao gravada, por isso fica separado de
`SectorStatus` (SPEC-006, D1). Serve depois as listas de propriedades e de cargos
(SPEC-019, D1a).
"""

from __future__ import annotations

from enum import Enum

from org_api.domain.sector import SectorStatus


class StatusFilter(str, Enum):
    """Valores aceitos em `status` de `listSectors` e `exportSectorsReport` (DEC-012)."""

    ALL = "all"
    ACTIVE = "active"
    INACTIVE = "inactive"


def sector_statuses(status: StatusFilter | None) -> frozenset[SectorStatus]:
    """Situacoes do setor que o filtro seleciona; vazio quer dizer sem filtro de situacao.

    Omitido, so os ativos (`RN-ORG-170`); `active` e `inactive`, so essa situacao
    (`RN-ORG-167` e `RN-ORG-168`); `all`, ativos e inativos (DEC-012).
    """

    if status is StatusFilter.ALL:
        return frozenset()
    if status is StatusFilter.INACTIVE:
        return frozenset({SectorStatus.INACTIVE})
    return frozenset({SectorStatus.ACTIVE})
