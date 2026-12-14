"""Vinculos do setor para a inativacao (TASK-ORG-015; ADR-052 e SPEC-010, D4).

O vinculo do setor a um tipo de propriedade (`RN-ORG-61`, ADR-017) vem dos setores por tipo.
Os usuarios e os convites pendentes do setor vem de `countStructureUserLinks`, do Servico de
Usuarios, em todas as propriedades.

O `SectorService` chama o inspetor dentro da gravacao da inativacao, com o setor bloqueado
(`SectorRepository.save`): no PostgreSQL, a leitura usa outra conexao, que ve os vinculos
gravados antes do bloqueio, e o vinculo simultaneo espera a inativacao terminar.
"""

from __future__ import annotations

from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import StructureLinkCounter


class PropertyTypeSectorLinkInspector:
    """Informa os tipos de propriedade, os usuarios e os convites ligados ao setor."""

    def __init__(
        self,
        property_type_sectors: PropertyTypeSectorRepository,
        link_counter: StructureLinkCounter,
    ) -> None:
        self._property_type_sectors = property_type_sectors
        self._link_counter = link_counter

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        types = self._property_type_sectors.types_of_sector(sector_id)
        count = self._link_counter.count_sector(sector_id)

        return SectorBlockingLinks(
            property_types=tuple(item.value for item in types),
            linked_users_count=count.linked_users_count,
            pending_invitations_count=count.pending_invitations_count,
        )
