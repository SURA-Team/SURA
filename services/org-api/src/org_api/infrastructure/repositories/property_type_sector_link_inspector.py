"""Vinculos do setor que impedem a inativacao, a partir dos vinculos por tipo (TASK-ORG-015).

Hoje so o vinculo do setor a um tipo de propriedade (`RN-ORG-61`, ADR-017) tem fonte. As
contagens de usuarios ativos, convites pendentes e responsabilidades por setor dependem do
Servico de Usuarios e ficam com a TASK-ORG-005; ate la, elas valem zero aqui.

O `SectorService` chama o inspetor dentro da gravacao da inativacao, com o setor bloqueado
(`SectorRepository.save`): no PostgreSQL, a leitura usa outra conexao, que ve os vinculos
gravados antes do bloqueio, e o vinculo simultaneo espera a inativacao terminar.
"""

from __future__ import annotations

from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks


class PropertyTypeSectorLinkInspector:
    """Informa os tipos de propriedade aos quais o setor esta vinculado."""

    def __init__(self, property_type_sectors: PropertyTypeSectorRepository) -> None:
        self._property_type_sectors = property_type_sectors

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        types = self._property_type_sectors.types_of_sector(sector_id)

        return SectorBlockingLinks(property_types=tuple(item.value for item in types))
