from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from history_support import HistoryNames, history_recorder
from invitation_cancellation_support import (
    FakeInvitationCanceller,
    RecordingCancellationFailureLog,
    build_cancellations,
)

from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCountUnavailableError,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.sector_service import SectorService
from org_api.domain.permissions import (
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryHistoryRepository,
    InMemoryPropertyRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorRepository,
)

FIXED_NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)


@dataclass
class FakeSectorLinkInspector:
    """Vinculos controlados pelos testes, no lugar das fontes que ainda nao existem."""

    links: dict[str, SectorBlockingLinks] = field(default_factory=dict)

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        return self.links.get(sector_id, SectorBlockingLinks())


@dataclass
class FakeSectorCollaboratorCounter:
    """Contagem de colaboradores por setor controlada pelos testes (TASK-ORG-026)."""

    counts: dict[str, int] = field(default_factory=dict)
    available: bool = True
    calls: list[list[str]] = field(default_factory=list)

    def count_by_sector(self, sector_ids: Sequence[str]) -> dict[str, int]:
        self.calls.append(list(sector_ids))
        if not self.available:
            raise SectorCollaboratorCountUnavailableError

        return {sector_id: self.counts.get(sector_id, 0) for sector_id in sector_ids}


@dataclass
class SectorContext:
    service: SectorService
    repository: InMemorySectorRepository
    audit: InMemoryAuditTrail
    links: FakeSectorLinkInspector
    type_sectors: InMemoryPropertyTypeSectorRepository
    properties: InMemoryPropertyRepository
    collaborators: FakeSectorCollaboratorCounter
    canceller: FakeInvitationCanceller
    failure_log: RecordingCancellationFailureLog
    history: InMemoryHistoryRepository
    history_names: HistoryNames


def sector_principal(*codes: str, user_id: str = "user-1") -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


SECTOR_ADMIN = sector_principal(SECTORS_READ, SECTORS_CREATE, SECTORS_UPDATE)


def build_sector_context() -> SectorContext:
    audit = InMemoryAuditTrail()
    canceller = FakeInvitationCanceller()
    failure_log = RecordingCancellationFailureLog()
    history = InMemoryHistoryRepository()
    history_names = HistoryNames()
    repository = InMemorySectorRepository(history=history)
    links = FakeSectorLinkInspector()
    type_sectors = InMemoryPropertyTypeSectorRepository(repository)
    properties = InMemoryPropertyRepository()
    collaborators = FakeSectorCollaboratorCounter()
    sequence = iter(range(1, 1000))
    service = SectorService(
        repository=repository,
        audit_trail=audit,
        history_recorder=history_recorder(history_names),
        link_inspector=links,
        property_type_sectors=type_sectors,
        property_counter=properties,
        code_sequence=InMemoryCodeSequence(),
        collaborator_counter=collaborators,
        cancellations=build_cancellations(audit, canceller, failure_log),
        sector_id_factory=lambda: f"sector-{next(sequence)}",
        audit_event_id_factory=lambda: f"audit-{next(sequence)}",
        clock=lambda: FIXED_NOW,
    )
    return SectorContext(
        service=service,
        repository=repository,
        audit=audit,
        links=links,
        type_sectors=type_sectors,
        properties=properties,
        collaborators=collaborators,
        canceller=canceller,
        failure_log=failure_log,
        history=history,
        history_names=history_names,
    )
