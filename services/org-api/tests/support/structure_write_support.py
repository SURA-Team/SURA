"""As operacoes de escrita da estrutura sobre um banco SQL, para o historico (SPEC-012, D3).

Cada operacao de `OPERATIONS` roda pelo caso de uso real, com os repositorios SQL e o
registrador real, sobre a estrutura gravada por `seed_structure`. Serve ao SQLite dos testes
unitarios e ao PostgreSQL dos testes de integracao.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from typing import Any

from invitation_cancellation_support import FakeInvitationCanceller, build_cancellations
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.history_recorder import NO_HISTORY, HistoryRecorder
from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.collaborator_counter import PropertyLinkCount
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.ports.user_lookup import UserLookupItem
from org_api.application.property_sector_service import PropertySectorService
from org_api.application.property_service import PropertyService
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.application.sector_job_title_service import SectorJobTitleService
from org_api.application.sector_service import SectorService
from org_api.application.user_manager_change_service import UserManagerChangeService
from org_api.domain import permissions
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.domain.property import (
    Property,
    PropertyData,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.property_sector_managers import SectorManager, SectorManagerRequest
from org_api.domain.sector import Sector, SectorType
from org_api.domain.user_manager_change import UserManagerChange, UserManagerChangeKind
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import Base
from org_api.infrastructure.database.models import StructureHistoryEntryModel
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    PostgresJobTitleRepository,
    PostgresPropertyManagerChangeRepository,
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
    RepositorySectorCatalog,
)

SEEDED_AT = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
ADMIN = Principal(
    "admin-1",
    tuple(
        GrantedPermission(code)
        for code in (
            permissions.PROPERTIES_CREATE,
            permissions.PROPERTIES_UPDATE,
            permissions.PROPERTY_SECTOR_MANAGERS_UPDATE,
            permissions.PROPERTY_TYPES_SECTORS_UPDATE,
            permissions.SECTORS_CREATE,
            permissions.SECTORS_UPDATE,
            permissions.SECTOR_JOB_TITLES_UPDATE,
            permissions.JOB_TITLES_CREATE,
            permissions.JOB_TITLES_UPDATE,
            permissions.JOB_TITLES_DELETE,
        )
    ),
)
SEEDED_ENTRY_ID = "item-ja-gravado"


class _Users:
    """Servico de Usuarios em que todos existem, com nome, e podem ser responsaveis."""

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        del property_id
        return {
            user_id: UserLookupItem(
                id=user_id,
                name=f"Nome {user_id}",
                manager_candidate=True,
                status="active",
                sector_collaborator=True if sector_id is not None else None,
            )
            for user_id in user_ids
        }


class _NoLinks:
    """Contagens zeradas e foto sem arquivo: nada impede as operacoes."""

    def count_active_collaborators(
        self, property_ids: Sequence[str], use_cache: bool = True
    ) -> dict[str, int]:
        del use_cache
        return dict.fromkeys(property_ids, 0)

    def count_property_links(self, property_ids: Sequence[str]) -> dict[str, PropertyLinkCount]:
        return {property_id: PropertyLinkCount(0, 0) for property_id in property_ids}

    def count_by_sector(self, sector_ids: Sequence[str]) -> dict[str, int]:
        return dict.fromkeys(sector_ids, 0)

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        del sector_id
        return SectorBlockingLinks()

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        del sector_id
        return StructureLinkCount(0, 0)

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, StructureLinkCount]:
        del sector_id
        return {job_title_id: StructureLinkCount(0, 0) for job_title_id in job_title_ids}

    def resolve_read_url(self, file_id: str) -> str | None:
        del file_id
        return None

    def link(self, file_id: str, property_id: str) -> None: ...

    def unlink(self, file_id: str, property_id: str) -> None: ...


@dataclass
class StructureServices:
    """Os sete casos de uso que escrevem, ligados ao mesmo banco e ao mesmo registrador."""

    session_factory: sessionmaker[Session]
    entry_id_factory: Callable[[], str]
    audit: InMemoryAuditTrail = field(default_factory=InMemoryAuditTrail)
    canceller: FakeInvitationCanceller = field(default_factory=FakeInvitationCanceller)

    def __post_init__(self) -> None:
        factory, links, users = self.session_factory, _NoLinks(), _Users()
        properties = PostgresPropertyRepository(factory)
        sectors = PostgresSectorRepository(factory)
        job_titles = PostgresJobTitleRepository(factory)
        types = PostgresPropertyTypeSectorRepository(factory)
        lists = PostgresPropertySectorManagerRepository(factory)
        sector_job_titles = PostgresSectorJobTitleRepository(factory)
        common: dict[str, Any] = {
            "audit_trail": self.audit,
            "history_recorder": HistoryRecorder(users, self.entry_id_factory),
            "clock": lambda: NOW,
        }
        cancelling: dict[str, Any] = {
            **common,
            "cancellations": build_cancellations(self.audit, self.canceller),
        }
        self.properties = PropertyService(
            repository=properties,
            code_sequence=InMemoryCodeSequence(100),
            collaborator_counter=links,
            photo_url_resolver=links,
            photo_file_links=links,
            user_lookup=users,
            sector_managers=lists,
            property_id_factory=lambda: "p-new",
            **cancelling,
        )
        self.sectors = SectorService(
            repository=sectors,
            link_inspector=links,
            property_type_sectors=types,
            property_counter=properties,
            code_sequence=InMemoryCodeSequence(100),
            collaborator_counter=links,
            sector_id_factory=lambda: "s-new",
            **cancelling,
        )
        self.job_titles = JobTitleService(
            repository=job_titles,
            code_sequence=InMemoryCodeSequence(100),
            job_title_id_factory=lambda: "c-new",
            **cancelling,
        )
        self.types = PropertyTypeSectorService(
            repository=types, sector_catalog=RepositorySectorCatalog(sectors), **cancelling
        )
        self.sector_job_titles = SectorJobTitleService(
            repository=sector_job_titles, sectors=sectors, job_titles=job_titles, link_counter=links, **cancelling
        )
        self.sector_managers = PropertySectorService(
            properties=properties,
            sectors=sectors,
            type_sectors=types,
            sector_managers=lists,
            sector_job_titles=sector_job_titles,
            job_titles=job_titles,
            user_lookup=users,
            **common,
        )
        self.user_changes = UserManagerChangeService(
            properties=properties,
            changes=PostgresPropertyManagerChangeRepository(factory),
            sector_managers=lists,
            **common,
        )


def property_data(name: str, document: str, *managers: str) -> PropertyData:
    """Hotel com `managers`, o primeiro como principal."""

    return PropertyData(
        name=name,
        document=document,
        type=PropertyType.HOTEL,
        status=PropertyStatus.ACTIVE,
        state_code="PR",
        city="Curitiba",
        zip_code="80000100",
        address_line="Rua A, 1",
        managers=tuple(
            PropertyManagerAssignment(user_id, position == 0, SEEDED_AT)
            for position, user_id in enumerate(managers)
        ),
    )


def seed_structure(session_factory: sessionmaker[Session]) -> None:
    """Dois hoteis, um inativo, setores e cargos, com um item ja gravado no historico.

    `p-1` tem `u-1` (principal) e `u-2`; o setor `s-1` e do tipo hotel, tem o cargo `c-1` e,
    em `p-1`, o responsavel `u-2`. `s-off` e `c-off` estao inativos.
    """

    properties = PostgresPropertyRepository(session_factory)
    for property_id, document in (("p-1", "11111111000111"), ("p-off", "22222222000122")):
        stored = Property(
            property_id=property_id,
            code=f"PRO-{property_id}",
            data=property_data(f"Hotel {property_id}", document, "u-1", "u-2"),
            created_at=SEEDED_AT,
            updated_at=SEEDED_AT,
        )
        properties.save(stored, NO_HISTORY)
        if property_id == "p-off":
            properties.inactivate(stored.inactivate(updated_at=SEEDED_AT), NO_HISTORY)

    sectors = PostgresSectorRepository(session_factory)
    for sector_id, name in (("s-1", "Recepção"), ("s-2", "Cozinha"), ("s-off", "Eventos")):
        sector = Sector.new(
            sector_id, name, SectorType.OPERATIONAL, SEEDED_AT, code=f"SET-{sector_id}"
        )
        sectors.save(sector, NO_HISTORY)
        if sector_id == "s-off":
            sectors.save(sector.inactivated(SEEDED_AT), NO_HISTORY)

    job_titles = PostgresJobTitleRepository(session_factory)
    for job_title_id, name in (("c-1", "Gerente"), ("c-2", "Recepcionista"), ("c-off", "Guia")):
        job_title = JobTitle.new(
            job_title_id, f"CAR-{job_title_id}", JobTitleData(name=name), SEEDED_AT
        )
        job_titles.save(job_title, NO_HISTORY)
        if job_title_id == "c-off":
            job_titles.save(job_title.inactivate(SEEDED_AT), NO_HISTORY)

    PostgresPropertyTypeSectorRepository(session_factory).replace(
        PropertyType.HOTEL, ("s-1",), 1, NO_HISTORY
    )
    PostgresSectorJobTitleRepository(session_factory).replace("s-1", ("c-1",), 1, NO_HISTORY)
    PostgresPropertySectorManagerRepository(session_factory).replace(
        "p-1", "s-1", (SectorManager("u-2", True, 0, SEEDED_AT, "admin-antigo"),), 1, NO_HISTORY
    )
    # O identificador repetido e o que faz a insercao de um item falhar nos testes.
    StructureServices(session_factory, lambda: SEEDED_ENTRY_ID).job_titles.update(
        ADMIN, "c-off", JobTitleData(name="Guia de turismo")
    )


def _update_property(services: StructureServices) -> object:
    data = property_data("Hotel Centro", "11111111000111", "u-3", "u-1")
    # A edicao nao traz o tipo nem a situacao (ADR-017 e ADR-037).
    changes = PropertyUpdate(
        **{item.name: getattr(data, item.name) for item in fields(PropertyUpdate)}
    )

    return services.properties.update(ADMIN, "p-1", changes, expected_version=1)


def _replace_sector_managers(services: StructureServices) -> object:
    target = services.sector_managers.target_for_replace(ADMIN, "p-1", "s-1", 2)

    return services.sector_managers.replace(ADMIN, target, (SectorManagerRequest("u-3", True),))


# Operacao, e os itens que ela deixa: `(registro, acao, origem)`.
OPERATIONS: dict[str, tuple[Callable[[StructureServices], object], list[tuple[str, str, Any]]]] = {
    "createProperty": (
        lambda st: st.properties.create(ADMIN, property_data("Hotel Novo", "33333333000133", "u-1")),
        [("p-new", "created", None)],
    ),
    "updateProperty": (
        _update_property,
        [("p-1", "updated", None), ("p-1", "managersChanged", None)],
    ),
    "inactivateProperty": (
        lambda st: st.properties.inactivate(ADMIN, "p-1", expected_version=1),
        [
            ("p-1", "inactivated", None),
            ("p-1", "managersChanged", "propertyInactivated"),
            ("p-1/s-1", "managersChanged", "propertyInactivated"),
        ],
    ),
    "activateProperty": (
        lambda st: st.properties.activate(
            ADMIN,
            "p-off",
            managers=(PropertyManagerAssignment("u-3", True),),
            expected_version=2,
        ),
        [("p-off", "activated", None), ("p-off", "managersChanged", None)],
    ),
    "replacePropertySectorManagers": (
        _replace_sector_managers,
        [("p-1/s-1", "managersChanged", None)],
    ),
    "applyUserPropertyManagerChange": (
        lambda st: st.user_changes.apply(
            "op-1", UserManagerChange("u-2", UserManagerChangeKind.INACTIVATION, "admin-1")
        ),
        [
            ("p-1", "managersChanged", "userInactivated"),
            ("p-1/s-1", "managersChanged", "userInactivated"),
        ],
    ),
    "replacePropertyTypeSectors": (
        lambda st: st.types.replace(ADMIN, PropertyType.HOTEL, ["s-2"], expected_version=2),
        [
            ("p-1", "linksChanged", "propertyTypeSectorsChanged"),
            ("p-off", "linksChanged", "propertyTypeSectorsChanged"),
            ("s-1", "linksChanged", None),
            ("s-2", "linksChanged", None),
            ("p-1/s-1", "managersChanged", "sectorRemovedFromType"),
        ],
    ),
    "createSector": (
        lambda st: st.sectors.create(ADMIN, "Lazer", SectorType.OPERATIONAL),
        [("s-new", "created", None)],
    ),
    "updateSector": (
        lambda st: st.sectors.update(ADMIN, "s-1", "Portaria", SectorType.SUPPORT, 1),
        [("s-1", "updated", None)],
    ),
    "inactivateSector": (
        lambda st: st.sectors.inactivate(ADMIN, "s-2", 1),
        [("s-2", "inactivated", None)],
    ),
    "activateSector": (
        lambda st: st.sectors.activate(ADMIN, "s-off", 2),
        [("s-off", "activated", None)],
    ),
    "replaceSectorJobTitles": (
        lambda st: st.sector_job_titles.replace(ADMIN, "s-1", ["c-2"], expected_version=2),
        [
            ("s-1", "linksChanged", None),
            ("c-1", "linksChanged", None),
            ("c-2", "linksChanged", None),
        ],
    ),
    "createJobTitle": (
        lambda st: st.job_titles.create(ADMIN, JobTitleData(name="Mensageiro")),
        [("c-new", "created", None)],
    ),
    "updateJobTitle": (
        lambda st: st.job_titles.update(ADMIN, "c-2", JobTitleData(name="Atendente")),
        [("c-2", "updated", None)],
    ),
    "updateJobTitleParent": (
        lambda st: st.job_titles.update_parent(ADMIN, "c-2", "c-1"),
        [("c-2", "linksChanged", None)],
    ),
    "inactivateJobTitle": (
        lambda st: st.job_titles.inactivate(ADMIN, "c-2"),
        [("c-2", "inactivated", None)],
    ),
    "activateJobTitle": (
        lambda st: st.job_titles.activate(ADMIN, "c-off"),
        [("c-off", "activated", None)],
    ),
}


def stored_rows(session_factory: sessionmaker[Session]) -> dict[str, list[tuple[Any, ...]]]:
    """Todas as linhas do banco, por tabela, para comparar antes e depois."""

    with session_factory() as session:
        return {
            table.name: sorted((tuple(row) for row in session.execute(select(table))), key=repr)
            for table in Base.metadata.sorted_tables
        }


def stored_entries(session_factory: sessionmaker[Session]) -> list[StructureHistoryEntryModel]:
    """Os itens gravados pela operacao, na ordem da gravacao, sem o da carga do teste."""

    with session_factory() as session:
        return list(
            session.scalars(
                select(StructureHistoryEntryModel)
                .where(StructureHistoryEntryModel.id != SEEDED_ENTRY_ID)
                .order_by(StructureHistoryEntryModel.sequence)
            )
        )


def entry_summary(entry: StructureHistoryEntryModel) -> tuple[str, str, str | None]:
    keys = (entry.property_id, entry.sector_id, entry.job_title_id)

    return "/".join(key for key in keys if key is not None), entry.action, entry.origin


# --- Efeitos automaticos das inativacoes e da exclusao (SPEC-010, FR-025) ----------------


def _list_with_job_titles(factory: sessionmaker[Session]) -> None:
    """`s-2`, sem tipo de propriedade, com os cargos `c-1` e `c-2`."""

    PostgresSectorJobTitleRepository(factory).replace("s-2", ("c-1", "c-2"), 1, NO_HISTORY)


def _child_below_c1(factory: sessionmaker[Session]) -> None:
    PostgresJobTitleRepository(factory).update_parent("c-2", "c-1", SEEDED_AT, NO_HISTORY)


def _child_below_new_job_title(factory: sessionmaker[Session]) -> None:
    """`c-2` abaixo de `c-3`, um cargo fora de qualquer lista, que pode ser excluido."""

    job_titles = PostgresJobTitleRepository(factory)
    parent = JobTitle.new("c-3", "CAR-c-3", JobTitleData(name="Supervisor"), SEEDED_AT)
    job_titles.save(parent, NO_HISTORY)
    job_titles.update_parent("c-2", "c-3", SEEDED_AT, NO_HISTORY)


# Preparacao, operacao e os itens que ela deixa: `(registro, acao, origem)`.
EFFECT_OPERATIONS: dict[
    str,
    tuple[
        Callable[[sessionmaker[Session]], None],
        Callable[[StructureServices], object],
        list[tuple[str, str, Any]],
    ],
] = {
    "inactivateSectorWithJobTitles": (
        _list_with_job_titles,
        lambda st: st.sectors.inactivate(ADMIN, "s-2", expected_version=1),
        [
            ("s-2", "inactivated", None),
            ("s-2", "linksChanged", "sectorInactivated"),
            ("c-1", "linksChanged", "sectorInactivated"),
            ("c-2", "linksChanged", "sectorInactivated"),
        ],
    ),
    "inactivateJobTitleWithSubordinate": (
        _child_below_c1,
        lambda st: st.job_titles.inactivate(ADMIN, "c-1"),
        [
            ("c-1", "inactivated", None),
            ("c-2", "linksChanged", "parentJobTitleInactivated"),
        ],
    ),
    "deleteJobTitleWithSubordinate": (
        _child_below_new_job_title,
        lambda st: st.job_titles.delete(ADMIN, "c-3"),
        [("c-2", "linksChanged", "parentJobTitleDeleted")],
    ),
}
