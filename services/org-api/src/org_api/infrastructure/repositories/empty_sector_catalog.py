"""Catalogo de setores sem nenhum setor, enquanto os setores nao estao neste servico."""

from __future__ import annotations

from collections.abc import Sequence

from org_api.application.ports.sector_catalog import SectorRef


class EmptySectorCatalog:
    """Nao conhece setor algum: qualquer identificador informado e inexistente.

    PENDENTE: os setores chegam com a TASK-ORG-009 (SURA#53). Quando ela entrar na `dev`,
    um adaptador sobre o repositorio de setores substitui este. Ate la, so a lista vazia
    de setores e aceita, e o vinculo de setores a um tipo falha fechado.
    """

    def find_by_ids(self, sector_ids: Sequence[str]) -> dict[str, SectorRef]:
        del sector_ids
        return {}


class InMemorySectorCatalog:
    """Catalogo em memoria, para testes e ambiente local."""

    def __init__(self, sectors: list[SectorRef] | None = None) -> None:
        self._sectors = {sector.sector_id: sector for sector in sectors or []}

    def find_by_ids(self, sector_ids: Sequence[str]) -> dict[str, SectorRef]:
        return {
            sector_id: self._sectors[sector_id]
            for sector_id in sector_ids
            if sector_id in self._sectors
        }
