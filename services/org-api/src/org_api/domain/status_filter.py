"""Filtro de situacao das listas de Estrutura Organizacional (`StatusFilter` do contrato).

`all` e um valor de filtro, e nao uma situacao gravada, por isso fica separado de
`SectorStatus` e de `JobTitleStatus` (SPEC-006, D1; SPEC-007, D1). Serve depois a lista
de propriedades (SPEC-019, D1a).
"""

from __future__ import annotations

from enum import Enum

from org_api.domain.sector import SectorStatus


class StatusFilter(str, Enum):
    """Valores aceitos em `status` de `listSectors`, `exportSectorsReport`, `listJobTitles`
    e `listProperties` (DEC-012 e ADR-048, item 2)."""

    ALL = "all"
    ACTIVE = "active"
    INACTIVE = "inactive"


def selected_statuses[StatusT: Enum](
    status: StatusFilter | None, status_type: type[StatusT]
) -> frozenset[StatusT]:
    """Situacoes de `status_type` (enum com `ACTIVE` e `INACTIVE`) que o filtro seleciona;
    vazio quer dizer sem filtro.

    Omitido, so os ativos (`RN-ORG-170`); `active` e `inactive`, so essa situacao
    (`RN-ORG-167` e `RN-ORG-168`); `all`, ativos e inativos (DEC-012).
    """

    if status is StatusFilter.ALL:
        return frozenset()
    if status is StatusFilter.INACTIVE:
        return frozenset({status_type["INACTIVE"]})
    return frozenset({status_type["ACTIVE"]})


def sector_statuses(status: StatusFilter | None) -> frozenset[SectorStatus]:
    """Situacoes do setor que o filtro seleciona (SPEC-006, D1)."""

    return selected_statuses(status, SectorStatus)
