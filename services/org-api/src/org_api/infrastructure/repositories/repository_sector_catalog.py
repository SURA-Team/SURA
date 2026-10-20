"""Catalogo de setores sobre o cadastro de setores do proprio servico (TASK-ORG-015)."""

from __future__ import annotations

from collections.abc import Sequence

from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.ports.sector_repository import SectorRepository


class RepositorySectorCatalog:
    """Informa os setores ativos cadastrados, para o vinculo de setores por tipo.

    So setores ativos sao aceitos em `replacePropertyTypeSectors`: um setor inativo ou
    inexistente nao aparece no resultado, e o vinculo responde HTTP 400.
    """

    def __init__(self, repository: SectorRepository) -> None:
        self._repository = repository

    def find_by_ids(self, sector_ids: Sequence[str]) -> dict[str, SectorRef]:
        found = self._repository.get_by_ids(tuple(dict.fromkeys(sector_ids)))

        return {
            sector_id: SectorRef(sector_id=sector.sector_id, name=sector.name)
            for sector_id, sector in found.items()
            if sector.is_active
        }
