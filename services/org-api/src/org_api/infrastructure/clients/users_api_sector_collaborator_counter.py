"""`collaboratorsCount` do setor pelo `countSectorUserLinks` do Servico de Usuarios (TASK-ORG-026).

Consulta a contagem dos setores pedidos em todas as propriedades do cadastro, inclusive as
inativas, e soma `linkedUsersCount` por setor. O cliente do Servico de Usuarios divide a
consulta em blocos de ate 100 setores e 100 propriedades e aplica timeout, retentativa da
leitura idempotente e o circuit breaker do servico (HLD 5.4). Nenhuma contagem e gravada
no banco de Estrutura Organizacional (ADR-001 e ADR-016).
"""

from __future__ import annotations

from collections.abc import Sequence

from org_api.application.ports.properties_of_type import PropertiesOfType
from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCountUnavailableError,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCounter,
    SectorLinkCountUnavailableError,
)
from org_api.domain.property import PropertyType


class UsersApiSectorCollaboratorCounter:
    """Implementa o port SectorCollaboratorCounter com as contagens por setor e propriedade.

    Sem setor pedido ou sem propriedade cadastrada, o Servico de Usuarios nao e consultado
    e todos os setores valem 0.
    """

    def __init__(self, properties: PropertiesOfType, counter: SectorLinkCounter) -> None:
        self._properties = properties
        self._counter = counter

    def count_by_sector(self, sector_ids: Sequence[str]) -> dict[str, int]:
        unique_sectors = list(dict.fromkeys(sector_ids))
        if not unique_sectors:
            return {}

        property_ids = [
            prop.property_id
            for property_type in PropertyType
            for prop in self._properties.list_by_type(property_type)
        ]
        totals = dict.fromkeys(unique_sectors, 0)
        if not property_ids:
            return totals

        try:
            counts = self._counter.count(unique_sectors, property_ids)
        except SectorLinkCountUnavailableError as exc:
            raise SectorCollaboratorCountUnavailableError from exc

        for (sector_id, _property_id), count in counts.items():
            if sector_id in totals:
                totals[sector_id] += count.linked_users_count

        return totals
