"""Estrutura em memoria para os testes do gestor organizacional (SPEC-035 e SPEC-038).

Propriedades com responsaveis (SPEC-013), setores, setores do tipo (ADR-017) e responsaveis
especificos do setor (SPEC-009), nos repositorios em memoria, e as consultas do gestor sobre
eles.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.organizational_manager_queries import (
    OrganizationalManagerQueries,
)
from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.repositories import (
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorRepository,
)

NOW = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)


def build_property(
    property_id: str,
    name: str,
    *,
    primary: str | None = "user-10",
    additional: tuple[str, ...] = (),
    property_type: PropertyType = PropertyType.HOTEL,
) -> Property:
    managers = tuple(
        PropertyManagerAssignment(user_id, primary=user_id == primary, started_at=NOW)
        for user_id in ((primary,) if primary else ()) + additional
    )
    return Property(
        property_id=property_id,
        code=f"PRO-{property_id[-1].zfill(4)}",
        data=PropertyData(
            name=name,
            document=f"4690519300012{property_id[-1]}",
            type=property_type,
            status=PropertyStatus.ACTIVE,
            state_code="PR",
            city="Curitiba",
            zip_code="80000100",
            address_line="Avenida Central, 120 — Centro",
            managers=managers,
        ),
        created_at=NOW,
        updated_at=NOW,
    )


@dataclass
class Structure:
    """Os repositorios em memoria que as consultas do gestor leem."""

    properties: InMemoryPropertyRepository = field(default_factory=InMemoryPropertyRepository)
    sectors: InMemorySectorRepository = field(default_factory=InMemorySectorRepository)
    sector_managers: InMemoryPropertySectorManagerRepository = field(
        default_factory=InMemoryPropertySectorManagerRepository
    )
    type_sectors: InMemoryPropertyTypeSectorRepository | None = None

    def __post_init__(self) -> None:
        if self.type_sectors is None:
            self.type_sectors = InMemoryPropertyTypeSectorRepository(
                sectors=self.sectors,
                properties=self.properties,
                sector_managers=self.sector_managers,
            )

    def add_property(self, prop: Property) -> Property:
        self.properties.save(prop, NO_HISTORY)
        return prop

    def add_sector(self, sector_id: str, name: str, *, active: bool = True) -> Sector:
        sector = Sector.new(sector_id, name, SectorType.OPERATIONAL, NOW, code=f"SET-{sector_id}")
        if not active:
            sector = sector.inactivated(NOW)
        self.sectors.save(sector, NO_HISTORY)
        return sector

    def link_sectors(self, property_type: PropertyType, *sector_ids: str) -> None:
        assert self.type_sectors is not None
        current = self.type_sectors.get(property_type)
        self.type_sectors.replace(property_type, sector_ids, current.version, NO_HISTORY)

    def set_sector_managers(
        self, property_id: str, sector_id: str, primary: str, *additional: str
    ) -> None:
        managers = [SectorManager(primary, True, 0, NOW, "admin")] + [
            SectorManager(user_id, False, index + 1, NOW, "admin")
            for index, user_id in enumerate(additional)
        ]
        current = self.sector_managers.get(property_id, sector_id)
        self.sector_managers.replace(
            property_id, sector_id, managers, current.version, lambda *args: ()
        )

    def queries(self) -> OrganizationalManagerQueries:
        assert self.type_sectors is not None
        return OrganizationalManagerQueries(
            properties=self.properties,
            sector_managers=self.sector_managers,
            type_sectors=self.type_sectors,
            sectors=self.sectors,
        )
