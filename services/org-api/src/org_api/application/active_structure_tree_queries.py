"""Estrutura ativa para o Servico de Usuarios (`getActiveStructureTree`, SPEC-019, T008).

Devolve, numa chamada entre servicos, as propriedades, os setores de cada tipo de
propriedade (ADR-017), os setores com os cargos da lista de cada um e os cargos com o
superior (ADR-030). So registros ativos (`RN-ORG-167`); cada lista em ordem alfabetica
pelo nome, e os identificadores de `sector_ids` e `job_title_ids` na ordem do nome do item
referenciado. O superior ausente ou inativo vira `None`: o cargo fica no topo.

O Servico de Usuarios corta a arvore pelo escopo e pelas travas de quem consulta; aqui nao
ha permissao de usuario (data-model.md, secoes 2 e 4).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from org_api.application.ports.job_title_repository import (
    JobTitleQuery,
    JobTitleRepository,
    JobTitleSortBy,
)
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.sector_repository import SectorQuery, SectorRepository
from org_api.domain.job_title import JobTitle, JobTitleStatus
from org_api.domain.property import PropertyType
from org_api.domain.sector import Sector, SectorStatus

# Fatia de leitura das listagens paginadas; a estrutura inteira e lida em fatias.
_BATCH = 500


@dataclass(frozen=True, slots=True)
class ActiveStructureProperty:
    id: str
    name: str
    type: PropertyType


@dataclass(frozen=True, slots=True)
class ActiveStructurePropertyType:
    type: PropertyType
    sector_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ActiveStructureSector:
    id: str
    name: str
    job_title_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ActiveStructureJobTitle:
    id: str
    name: str
    parent_job_title_id: str | None


@dataclass(frozen=True, slots=True)
class ActiveStructureTree:
    properties: tuple[ActiveStructureProperty, ...]
    property_type_sectors: tuple[ActiveStructurePropertyType, ...]
    sectors: tuple[ActiveStructureSector, ...]
    job_titles: tuple[ActiveStructureJobTitle, ...]


def _by_name[ItemT](items: Iterable[ItemT], name: Callable[[ItemT], str], key: Callable[[ItemT], str]):
    return sorted(items, key=lambda item: (name(item).casefold(), key(item)))


@dataclass
class ActiveStructureTreeQueries:
    properties: PropertyRepository
    property_type_sectors: PropertyTypeSectorRepository
    sectors: SectorRepository
    sector_job_titles: SectorJobTitleRepository
    job_titles: JobTitleRepository

    def get(self) -> ActiveStructureTree:
        """A estrutura ativa inteira, sem paginacao."""

        properties = _by_name(
            (prop for prop in self.properties.list_selectable() if not prop.is_inactive),
            lambda prop: prop.data.name,
            lambda prop: prop.property_id,
        )
        sectors = self._active_sectors()
        job_titles = self._active_job_titles()

        sector_order = {sector.sector_id: index for index, sector in enumerate(sectors)}
        job_title_order = {item.job_title_id: index for index, item in enumerate(job_titles)}

        def ordered(ids: Iterable[str], order: dict[str, int]) -> tuple[str, ...]:
            return tuple(sorted({item for item in ids if item in order}, key=order.__getitem__))

        return ActiveStructureTree(
            properties=tuple(
                ActiveStructureProperty(id=prop.property_id, name=prop.data.name, type=prop.data.type)
                for prop in properties
            ),
            property_type_sectors=tuple(
                ActiveStructurePropertyType(
                    type=property_type,
                    sector_ids=ordered(
                        self.property_type_sectors.get(property_type).sector_ids, sector_order
                    ),
                )
                for property_type in PropertyType
            ),
            sectors=tuple(
                ActiveStructureSector(
                    id=sector.sector_id,
                    name=sector.name,
                    job_title_ids=ordered(
                        self.sector_job_titles.get(sector.sector_id).job_title_ids,
                        job_title_order,
                    ),
                )
                for sector in sectors
            ),
            job_titles=tuple(
                ActiveStructureJobTitle(
                    id=item.job_title_id,
                    name=item.data.name,
                    parent_job_title_id=(
                        item.parent_job_title_id
                        if item.parent_job_title_id in job_title_order
                        else None
                    ),
                )
                for item in job_titles
            ),
        )

    def _active_sectors(self) -> list[Sector]:
        found: list[Sector] = []
        while True:
            page = self.sectors.list_page(
                SectorQuery(
                    statuses=frozenset({SectorStatus.ACTIVE}),
                    search_text=None,
                    sector_type=None,
                    sector_ids=None,
                    sort_by=ListSortBy.NAME,
                    descending=False,
                    offset=len(found),
                    limit=_BATCH,
                )
            )
            found.extend(page.items)
            if not page.items or len(found) >= page.total_items:
                break
        return _by_name(found, lambda sector: sector.name, lambda sector: sector.sector_id)

    def _active_job_titles(self) -> list[JobTitle]:
        found: list[JobTitle] = []
        while True:
            page = self.job_titles.list_page(
                JobTitleQuery(
                    statuses=frozenset({JobTitleStatus.ACTIVE}),
                    search=None,
                    sort_by=JobTitleSortBy.NAME,
                    descending=False,
                    offset=len(found),
                    limit=_BATCH,
                )
            )
            found.extend(page.items)
            if not page.items or len(found) >= page.total_items:
                break
        return _by_name(found, lambda item: item.data.name, lambda item: item.job_title_id)
