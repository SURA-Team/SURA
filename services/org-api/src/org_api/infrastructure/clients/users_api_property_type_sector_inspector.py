"""Retirada de setor do tipo de propriedade bloqueada pelo Servico de Usuarios (TASK-USER-012).

Para os setores retirados, consulta `countSectorUserLinks` em todas as propriedades do tipo
e informa os setores com usuarios ativos em alguma delas (ADR-017 e ADR-052,
`SECTOR_HAS_LINKED_USERS`) e o total de convites pendentes, que nao impedem.
Nenhuma contagem e gravada no banco de Estrutura Organizacional (ADR-001 e ADR-016).
"""

from __future__ import annotations

from collections.abc import Sequence

from org_api.application.ports.properties_of_type import PropertiesOfType
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    BlockingProperty,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorCatalog
from org_api.application.ports.sector_link_counter import SectorLinkCounter
from org_api.domain.property import PropertyType


class UsersApiPropertyTypeSectorInspector:
    """Implementa o port PropertyTypeSectorInspector com as contagens do Servico de Usuarios.

    Sem propriedade do tipo, nenhum setor tem vinculo nelas e o Servico de Usuarios nao e
    consultado. Com ele indisponivel, propaga `SectorLinkCountUnavailableError`.
    """

    def __init__(
        self,
        properties: PropertiesOfType,
        sector_catalog: SectorCatalog,
        counter: SectorLinkCounter,
    ) -> None:
        self._properties = properties
        self._sector_catalog = sector_catalog
        self._counter = counter

    def inspect_removal(
        self,
        property_type: PropertyType,
        sector_ids: Sequence[str],
    ) -> SectorRemovalLinks:
        properties = self._properties.list_by_type(property_type)
        if not sector_ids or not properties:
            return SectorRemovalLinks()

        property_ids = tuple(prop.property_id for prop in properties)
        counts = self._counter.count(sector_ids, property_ids)
        names = self._sector_catalog.find_by_ids(sector_ids)
        blocked: list[BlockedSector] = []

        for sector_id in sector_ids:
            blocking = tuple(
                BlockingProperty(
                    property_id=prop.property_id,
                    name=prop.data.name,
                    linked_users_count=count.linked_users_count,
                    pending_invitations_count=count.pending_invitations_count,
                )
                for prop in properties
                if (count := counts.get((sector_id, prop.property_id))) is not None
                and count.blocks_removal
            )
            if blocking:
                sector = names.get(sector_id)
                blocked.append(
                    BlockedSector(sector_id, sector.name if sector else sector_id, blocking)
                )

        return SectorRemovalLinks(
            blocked=tuple(blocked),
            pending_invitations_count=sum(
                count.pending_invitations_count for count in counts.values()
            ),
            property_ids=property_ids,
        )
