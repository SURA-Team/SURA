"""Consultas internas da Estrutura para o Servico de Arquivos (SPEC-002; ADR-054, item 8).

Atendem `getUserManagedUnits`, `getUnitManagers` e `listPropertyDirectory`. Nao conferem permissao de
usuario: o chamador e autenticado pelo token de servico (ADR-031). Somente leitura, sem
paginacao e sem guardar resposta.
"""

from __future__ import annotations

from dataclasses import dataclass

from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_sector_manager_repository import (
    PropertySectorManagerRepository,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.domain.property import Property
from org_api.domain.sector import Sector, SectorStatus


@dataclass(frozen=True, slots=True)
class ManagedUnits:
    """Propriedades e pares (propriedade, setor) de que a pessoa e responsavel."""

    property_ids: tuple[str, ...]
    property_sectors: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class DirectoryProperty:
    """Propriedade ativa e os setores ativos dela, os dois ordenados pelo nome."""

    prop: Property
    sectors: tuple[Sector, ...]


class FilesStructureQueries:
    def __init__(
        self,
        properties: PropertyRepository,
        sectors: SectorRepository,
        type_sectors: PropertyTypeSectorRepository,
        sector_managers: PropertySectorManagerRepository,
    ) -> None:
        self._properties = properties
        self._sectors = sectors
        self._type_sectors = type_sectors
        self._sector_managers = sector_managers

    def managed_units(self, user_id: str) -> ManagedUnits:
        """As duas responsabilidades nao se confundem (`RN-ORG-52` e `RN-ORG-53`).

        Propriedade inativa nao tem responsaveis (`RN-ORG-40`) e nao aparece. Pessoa
        desconhecida ou sem responsabilidade volta com as duas listas vazias.
        """

        lists = self._sector_managers.lists_of_user(user_id)
        listed = self._properties.get_by_ids(
            tuple(dict.fromkeys(item.property_id for item in lists))
        )

        return ManagedUnits(
            property_ids=tuple(
                prop.property_id
                for prop in self._properties.list_by_manager(user_id)
                if prop.accepts_new_links
            ),
            property_sectors=tuple(
                (item.property_id, item.sector_id)
                for item in lists
                if (prop := listed.get(item.property_id)) is not None and prop.accepts_new_links
            ),
        )

    def unit_managers(self, property_id: str, sector_id: str | None) -> tuple[str, ...]:
        """O inverso de `managed_units`: quem gerencia a propriedade ou o setor nela.

        Com setor, so os responsaveis do setor, e nao os da propriedade (ADR-054, item 2).
        Unidade desconhecida, inativa ou sem responsavel volta vazia.
        """

        prop = self._properties.get_by_ids((property_id,)).get(property_id)
        if prop is None or not prop.accepts_new_links:
            return ()

        managers = (
            prop.data.managers
            if sector_id is None
            else self._sector_managers.get(property_id, sector_id).managers
        )

        return tuple(manager.user_id for manager in managers)

    def property_directory(self) -> tuple[DirectoryProperty, ...]:
        properties = sorted(
            self._properties.list_selectable(),
            key=lambda prop: (prop.data.name.casefold(), prop.property_id),
        )
        # Os setores sao os do tipo da propriedade (ADR-017): uma consulta por tipo.
        by_type = {
            property_type: self._active_sectors(
                self._type_sectors.get(property_type).sector_ids
            )
            for property_type in {prop.data.type for prop in properties}
        }

        return tuple(
            DirectoryProperty(prop, by_type[prop.data.type]) for prop in properties
        )

    def _active_sectors(self, sector_ids: tuple[str, ...]) -> tuple[Sector, ...]:
        found = self._sectors.get_by_ids(tuple(sector_ids))

        return tuple(
            sorted(
                (s for s in found.values() if s.status is SectorStatus.ACTIVE),
                key=lambda s: (s.name.casefold(), s.sector_id),
            )
        )
