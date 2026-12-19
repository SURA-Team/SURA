"""A auditoria nao muda com o historico ligado (SPEC-012, T018; cenario 1.8; FR-012, ADR-029).

Cada operacao de escrita emite os mesmos eventos, com os mesmos metadados de antes, com o
Servico de Usuarios respondendo ou fora do ar. As operacoes rodam com o registrador real,
e o teste confere que ele gravou: sem isso, a auditoria igual nao provaria nada.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

import pytest
from history_support import HistoryNames, history_recorder
from invitation_cancellation_support import build_cancellations
from job_title_fixtures import ADMIN as JOB_TITLE_ADMIN
from job_title_fixtures import build_job_title_context
from property_fixtures import (
    ADMIN,
    C1,
    C2,
    FIXED_NOW,
    FakeUserLookup,
    build_context,
    inactivate_current,
    managers_of,
    principal_with,
    property_data,
    property_update,
    update_current,
)
from sector_fixtures import SECTOR_ADMIN, build_sector_context

from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.application.user_manager_change_service import UserManagerChangeService
from org_api.domain.audit import AuditEvent
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.permissions import (
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
)
from org_api.domain.property import Property, PropertyType
from org_api.domain.property_managers import (
    PropertyManagerAssignment,
)
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.sector import Sector, SectorType
from org_api.domain.user_manager_change import UserManagerChange, UserManagerChangeKind
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryJobTitleRepository,
    InMemoryPropertyManagerChangeRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
    RepositorySectorCatalog,
)

# Com os nomes disponiveis e com o Servico de Usuarios fora do ar.
names_available = pytest.mark.parametrize("available", [True, False], ids=["com-nomes", "sem-nomes"])


class _SemUsuarios:
    """Contagens do Servico de Usuarios sem vinculo nem convite."""

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        del sector_id
        return StructureLinkCount(0, 0)

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, StructureLinkCount]:
        del sector_id
        return {job_title_id: StructureLinkCount(0, 0) for job_title_id in job_title_ids}


def _audited(events: Iterable[AuditEvent]) -> list[tuple[Any, ...]]:
    return [
        (event.action.value, event.resource_type, event.resource_id, event.user_id, event.metadata)
        for event in events
    ]


def _managers(*roles: tuple[str, bool]) -> list[dict[str, Any]]:
    return [{"userId": user_id, "primary": primary} for user_id, primary in roles]


def _ended(
    sector_id: str, user_id: str, reason: str, operation_id: str | None = None
) -> dict[str, Any]:
    """Metadados da lista que ficou vazia em `p1` (SPEC-009, D10)."""

    metadata: dict[str, Any] = {
        "propertyId": "property-1",
        "sectorId": sector_id,
        "addedUserIds": [],
        "removedUserIds": [user_id],
        "previousPrimaryUserId": user_id,
        "newPrimaryUserId": None,
        "version": 3,
        "reason": reason,
    }

    return metadata if operation_id is None else {**metadata, "operationId": operation_id}


def _seed_list(
    repository: InMemoryPropertySectorManagerRepository, sector_id: str, user_id: str
) -> None:
    manager = SectorManager(user_id, True, 0, FIXED_NOW, "admin-antigo")
    repository.replace("property-1", sector_id, (manager,), 1, NO_HISTORY)


def _property(*managers: PropertyManagerAssignment) -> Property:
    return Property(
        property_id="property-1",
        code="PRO-0001",
        data=property_data(managers=managers),
        created_at=FIXED_NOW,
        updated_at=FIXED_NOW,
    )


def _sectors(*sector_ids: str) -> Sequence[Sector]:
    return [
        Sector.new(sector_id, sector_id, SectorType.OPERATIONAL, FIXED_NOW, code=f"SET-{sector_id}")
        for sector_id in sector_ids
    ]


@names_available
def test_PropriedadeEmiteOsMesmosEventos(available: bool) -> None:
    ctx = build_context(FakeUserLookup())
    ctx.history_names.available = available
    property_id = ctx.service.create(
        ADMIN, property_data(managers=managers_of(C1))
    ).property.property_id
    _seed_list(ctx.sector_managers, "s-1", "u-1")

    update_current(
        ctx, ADMIN, property_id, property_update(city="Londrina", managers=managers_of(C2, C1))
    )
    inactivate_current(ctx, ADMIN, property_id)
    ctx.service.activate(ADMIN, property_id, managers=managers_of(C1), expected_version=3)

    ended = [
        {
            "userId": user_id,
            "primary": primary,
            "scope": "property",
            "propertyId": property_id,
            "endedAt": FIXED_NOW.isoformat(),
            "origin": "inactivateProperty",
        }
        for user_id, primary in ((C2, True), (C1, False))
    ]
    resource = ("property", property_id, "user-1")
    assert _audited(ctx.audit.list_events()) == [
        ("PropertyCreated", *resource, {}),
        ("PropertyUpdated", *resource, {}),
        (
            "PropertyManagersChanged",
            *resource,
            {
                "origin": "update",
                "previousManagers": _managers((C1, True)),
                "managers": _managers((C2, True), (C1, False)),
            },
        ),
        (
            "PropertyInactivated",
            *resource,
            {"endedResponsibilities": ended, "cancelledInvitationsCount": 0, "operationKey": "operation-1"},
        ),
        (
            "PropertySectorManagersEnded",
            "propertySector",
            f"{property_id}/s-1",
            "user-1",
            _ended("s-1", "u-1", "propertyInactivated"),
        ),
        ("PropertyActivated", *resource, {}),
        (
            "PropertyManagersChanged",
            *resource,
            {
                "origin": "activate",
                "previousManagers": [],
                "managers": _managers((C1, True)),
            },
        ),
    ]
    assert len(ctx.history.entries) == 8


@names_available
def test_SetorEmiteOsMesmosEventos(available: bool) -> None:
    ctx = build_sector_context()
    ctx.history_names.available = available
    sector = ctx.service.create(SECTOR_ADMIN, "Recepção", SectorType.OPERATIONAL).sector

    ctx.service.update(SECTOR_ADMIN, sector.sector_id, "Portaria", SectorType.SUPPORT, 1)
    ctx.service.inactivate(SECTOR_ADMIN, sector.sector_id, 2)
    ctx.service.activate(SECTOR_ADMIN, sector.sector_id, 3)

    assert _audited(ctx.audit.list_events()) == [
        (action, "sector", sector.sector_id, "user-1", metadata)
        for action, metadata in (
            ("SectorCreated", {}),
            ("SectorUpdated", {}),
            (
                "SectorInactivated",
                {
                    "removedJobTitlesCount": 0,
                    "cancelledInvitationsCount": 0,
                    "operationKey": "operation-1",
                },
            ),
            ("SectorActivated", {}),
        )
    ]
    assert len(ctx.history.entries) == 4


@names_available
def test_CargoEmiteOsMesmosEventos(available: bool) -> None:
    ctx = build_job_title_context()
    ctx.history_names.available = available
    parent = ctx.service.create(JOB_TITLE_ADMIN, JobTitleData(name="Gerente")).job_title_id
    child = ctx.service.create(JOB_TITLE_ADMIN, JobTitleData(name="Recepcionista")).job_title_id

    ctx.service.update(JOB_TITLE_ADMIN, child, JobTitleData(name="Atendente"))
    ctx.service.update_parent(JOB_TITLE_ADMIN, child, parent)
    ctx.service.inactivate(JOB_TITLE_ADMIN, child)
    ctx.service.activate(JOB_TITLE_ADMIN, child)
    ctx.service.delete(JOB_TITLE_ADMIN, child)

    resource = ("job_title", child, "user-1")
    assert _audited(ctx.audit.list_events()) == [
        ("JobTitleCreated", "job_title", parent, "user-1", {}),
        ("JobTitleCreated", *resource, {}),
        ("JobTitleUpdated", *resource, {}),
        (
            "JobTitleParentUpdated",
            *resource,
            {"previousParentJobTitleId": None, "parentJobTitleId": parent},
        ),
        (
            "JobTitleInactivated",
            *resource,
            {
                "relinkedJobTitleIds": [],
                "inheritedParentJobTitleId": parent,
                "cancelledInvitationsCount": 0,
                "operationKey": "operation-1",
            },
        ),
        ("JobTitleActivated", *resource, {}),
        ("JobTitleDeleted", *resource, {"relinkedJobTitleIds": [], "inheritedParentJobTitleId": parent}),
    ]
    # A exclusao nao tem item (research D5).
    assert len(ctx.history.entries) == 6


@names_available
def test_SetoresDoTipoECargosDoSetorEmitemOsMesmosEventos(available: bool) -> None:
    audit, names = InMemoryAuditTrail(), HistoryNames(available=available)
    sectors = InMemorySectorRepository(_sectors("s-1", "s-2"))
    lists = InMemoryPropertySectorManagerRepository()
    types = InMemoryPropertyTypeSectorRepository(
        sectors, properties=InMemoryPropertyRepository([_property()]), sector_managers=lists
    )
    types.replace(PropertyType.HOTEL, ("s-1",), 1, NO_HISTORY)
    _seed_list(lists, "s-1", "u-1")
    job_titles = InMemoryJobTitleRepository()
    job_titles.save(JobTitle.new("c-1", "CAR-0001", JobTitleData("Gerente"), FIXED_NOW), NO_HISTORY)
    sector_job_titles = InMemorySectorJobTitleRepository(sectors, job_titles)

    PropertyTypeSectorService(
        repository=types,
        sector_catalog=RepositorySectorCatalog(sectors),
        audit_trail=audit,
        cancellations=build_cancellations(audit),
        history_recorder=history_recorder(names),
        clock=lambda: FIXED_NOW,
    ).replace(
        principal_with(PROPERTY_TYPES_SECTORS_UPDATE), PropertyType.HOTEL, ["s-2"], expected_version=2
    )
    SectorJobTitleService(
        repository=sector_job_titles,
        sectors=sectors,
        job_titles=job_titles,
        audit_trail=audit,
        link_counter=_SemUsuarios(),
        cancellations=build_cancellations(audit),
        history_recorder=history_recorder(names),
        clock=lambda: FIXED_NOW,
    ).replace(principal_with(SECTOR_JOB_TITLES_UPDATE), "s-2", ["c-1"], expected_version=1)

    assert _audited(audit.list_events()) == [
        ("PropertyTypeSectorsReplaced", "property_type", "hotel", "user-1", {"cancelledInvitationsCount": 0}),
        (
            "PropertySectorManagersEnded",
            "propertySector",
            "property-1/s-1",
            "user-1",
            _ended("s-1", "u-1", "sectorRemovedFromType"),
        ),
        ("SectorJobTitlesReplaced", "sector", "s-2", "user-1", {"cancelledInvitationsCount": 0}),
    ]
    assert len(types.history.entries) == 4
    assert len(sector_job_titles.history.entries) == 2


@names_available
def test_MudancaDeUsuarioEmiteOsMesmosEventos(available: bool) -> None:
    lists = InMemoryPropertySectorManagerRepository()
    properties = InMemoryPropertyRepository(
        [
            _property(
                PropertyManagerAssignment(C1, True, FIXED_NOW),
                PropertyManagerAssignment(C2, False, FIXED_NOW),
            )
        ],
        sector_managers=lists,
    )
    _seed_list(lists, "s-1", C2)
    audit = InMemoryAuditTrail()
    service = UserManagerChangeService(
        properties=properties,
        changes=InMemoryPropertyManagerChangeRepository(properties),
        audit_trail=audit,
        history_recorder=history_recorder(HistoryNames(available=available)),
        sector_managers=lists,
        clock=lambda: FIXED_NOW,
    )

    service.apply("i-1", UserManagerChange(C2, UserManagerChangeKind.INACTIVATION, "user-admin"))

    assert _audited(audit.list_events()) == [
        (
            "PropertyManagersChanged",
            "property",
            "property-1",
            "user-admin",
            {
                "origin": "inactivation",
                "previousManagers": _managers((C1, True), (C2, False)),
                "managers": _managers((C1, True)),
                "operationId": "i-1",
            },
        ),
        (
            "PropertySectorManagersEnded",
            "propertySector",
            "property-1/s-1",
            "user-admin",
            _ended("s-1", C2, "userInactivated", "i-1"),
        ),
    ]
    assert len(properties.history.entries) == 2
