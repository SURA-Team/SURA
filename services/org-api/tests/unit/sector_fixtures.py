from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.sector_service import SectorService
from org_api.domain.job_title import JobTitleRef
from org_api.domain.permissions import (
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorRepository,
)

FIXED_NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


@dataclass
class FakeJobTitleCatalog:
    """Catalogo controlado pelos testes, no lugar do que a TASK-ORG-004 vai entregar."""

    job_titles: dict[str, JobTitleRef] = field(default_factory=dict)
    calls: list[tuple[str, ...]] = field(default_factory=list)
    job_titles_by_sector: dict[str, list[str]] = field(default_factory=dict)
    inactivated: list[str] = field(default_factory=list)

    def find_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitleRef]:
        self.calls.append(job_title_ids)
        return {
            job_title_id: self.job_titles[job_title_id]
            for job_title_id in job_title_ids
            if job_title_id in self.job_titles
        }

    def inactivate_by_sector(self, sector_id: str) -> tuple[str, ...]:
        ids = tuple(self.job_titles_by_sector.pop(sector_id, []))
        self.inactivated.extend(ids)
        return ids


@dataclass
class FakeSectorLinkInspector:
    """Vinculos controlados pelos testes, no lugar das fontes que ainda nao existem."""

    links: dict[str, SectorBlockingLinks] = field(default_factory=dict)

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        return self.links.get(sector_id, SectorBlockingLinks())


@dataclass
class SectorContext:
    service: SectorService
    repository: InMemorySectorRepository
    audit: InMemoryAuditTrail
    catalog: FakeJobTitleCatalog
    links: FakeSectorLinkInspector
    type_sectors: InMemoryPropertyTypeSectorRepository
    properties: InMemoryPropertyRepository


def sector_principal(*codes: str, user_id: str = "user-1") -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


SECTOR_ADMIN = sector_principal(SECTORS_READ, SECTORS_CREATE, SECTORS_UPDATE)


def build_sector_context() -> SectorContext:
    audit = InMemoryAuditTrail()
    repository = InMemorySectorRepository()
    catalog = FakeJobTitleCatalog()
    links = FakeSectorLinkInspector()
    type_sectors = InMemoryPropertyTypeSectorRepository()
    properties = InMemoryPropertyRepository()
    sequence = iter(range(1, 1000))
    service = SectorService(
        repository=repository,
        job_title_catalog=catalog,
        audit_trail=audit,
        link_inspector=links,
        property_type_sectors=type_sectors,
        property_counter=properties,
        sector_id_factory=lambda: f"sector-{next(sequence)}",
        audit_event_id_factory=lambda: f"audit-{next(sequence)}",
        clock=lambda: FIXED_NOW,
    )
    return SectorContext(
        service=service,
        repository=repository,
        audit=audit,
        catalog=catalog,
        links=links,
        type_sectors=type_sectors,
        properties=properties,
    )
