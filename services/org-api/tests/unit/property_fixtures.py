from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, fields
from datetime import UTC, datetime

from history_support import HistoryNames, history_recorder
from invitation_cancellation_support import (
    FakeInvitationCanceller,
    RecordingCancellationFailureLog,
    build_cancellations,
)

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
    PropertyLinkCount,
)
from org_api.application.ports.photo_file_links import (
    FILE_NOT_FOUND,
    FILES_API_UNAVAILABLE,
    PhotoFileLinkError,
)
from org_api.application.ports.photo_url_resolver import PhotoUrlUnavailableError
from org_api.application.ports.property_job_titles import (
    PropertyJobTitlesUnavailableError,
)
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.application.property_service import PropertyService
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.domain.property import (
    PropertyData,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
)
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryHistoryRepository,
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
)

FIXED_NOW = datetime(2026, 10, 5, 12, 0, tzinfo=UTC)

# Situacoes da tabela de casos da SPEC-013 (contracts/casos-de-teste-dos-responsaveis.md):
# C1 e C2 sao candidatos validos, NC nao e candidato, R e o gerente regional, adicional
# em dois hoteis sem trabalhar em nenhum (RN-ORG-51).
C1 = "user-10"
C2 = "user-20"
C3 = "user-30"
NC = "user-90"
R = "user-regional"
DEFAULT_CANDIDATES = (C1, C2, C3, "user-40", "user-50", "user-60", R)


def managers_of(*user_ids: str, primary: str | None = None) -> tuple[PropertyManagerAssignment, ...]:
    """Lista de responsaveis na entrada; o principal e `primary` ou o primeiro."""

    chosen = primary or (user_ids[0] if user_ids else None)

    return tuple(
        PropertyManagerAssignment(user_id=user_id, primary=user_id == chosen)
        for user_id in user_ids
    )


# P1: um responsavel (A principal); P2: dois (A principal, B adicional); P5: cinco.
P1_MANAGERS = managers_of(C1)
P2_MANAGERS = managers_of(C1, C2)
P5_MANAGERS = managers_of(C1, C2, C3, "user-40", "user-50")


@dataclass
class FakeUserLookup:
    """`lookupUsersByIds` controlado pelos testes (SPEC-013, T002).

    `candidates` sao os usuarios com `managerCandidate` verdadeiro; `names` os que tem
    nome; `scoped` os candidatos so na propriedade do vinculo (SPEC-020).
    """

    candidates: set[str] = field(default_factory=lambda: set(DEFAULT_CANDIDATES))
    names: dict[str, str] = field(
        default_factory=lambda: {user_id: f"Nome {user_id}" for user_id in DEFAULT_CANDIDATES}
    )
    known: set[str] = field(default_factory=lambda: set(DEFAULT_CANDIDATES) | {NC})
    scoped: dict[str, str] = field(default_factory=dict)
    available: bool = True
    calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)
    # Vinculo oficial (`propertyId`, `jobTitleId`) de cada usuario (SPEC-013, research D10).
    links: dict[str, tuple[str | None, str | None]] = field(default_factory=dict)

    def lookup(
        self, user_ids: Sequence[str], property_id: str | None = None
    ) -> Mapping[str, UserLookupItem]:
        self.calls.append((tuple(user_ids), property_id))
        if not self.available:
            raise UserLookupUnavailableError

        return {
            user_id: UserLookupItem(
                id=user_id,
                name=self.names.get(user_id),
                manager_candidate=self._is_candidate(user_id, property_id),
                property_id=self.links.get(user_id, (None, None))[0],
                job_title_id=self.links.get(user_id, (None, None))[1],
            )
            for user_id in user_ids
            if user_id in self.known
        }

    def _is_candidate(self, user_id: str, property_id: str | None) -> bool:
        if user_id in self.scoped:
            return property_id is not None and self.scoped[user_id] == property_id
        return user_id in self.candidates


@dataclass
class FakeCollaboratorCounter:
    """Contador controlado pelos testes; None simula o Servico de Usuarios fora do ar."""

    counts: dict[str, int] = field(default_factory=dict)
    pending_invitations: dict[str, int] = field(default_factory=dict)
    available: bool = True
    calls: list[list[str]] = field(default_factory=list)
    link_calls: list[list[str]] = field(default_factory=list)

    def count_active_collaborators(self, property_ids: Sequence[str]) -> dict[str, int]:
        self.calls.append(list(property_ids))
        if not self.available:
            raise CollaboratorCountUnavailableError

        return {property_id: self.counts.get(property_id, 0) for property_id in property_ids}

    def count_property_links(self, property_ids: Sequence[str]) -> dict[str, PropertyLinkCount]:
        self.link_calls.append(list(property_ids))
        if not self.available:
            raise CollaboratorCountUnavailableError

        return {
            property_id: PropertyLinkCount(
                self.counts.get(property_id, 0), self.pending_invitations.get(property_id, 0)
            )
            for property_id in property_ids
        }


@dataclass
class FakePropertyJobTitles:
    """Cargos por propriedade controlados pelos testes (TASK-ORG-010)."""

    job_titles: dict[str, tuple[str, ...]] = field(default_factory=dict)
    available: bool = True
    calls: list[list[str]] = field(default_factory=list)

    def job_title_ids_by_property(self, property_ids: Sequence[str]) -> dict[str, tuple[str, ...]]:
        self.calls.append(list(property_ids))
        if not self.available:
            raise PropertyJobTitlesUnavailableError

        return {property_id: self.job_titles.get(property_id, ()) for property_id in property_ids}


@dataclass
class FakePhotoUrlResolver:
    """Servico de Arquivos controlado pelos testes; cada chamada emite uma URL nova."""

    available: bool = True
    without_content: set[str] = field(default_factory=set)
    calls: list[str] = field(default_factory=list)

    def resolve_read_url(self, file_id: str) -> str | None:
        self.calls.append(file_id)
        if not self.available:
            raise PhotoUrlUnavailableError
        if file_id in self.without_content:
            return None

        return f"https://s3.local/{file_id}?assinatura={len(self.calls)}"


@dataclass
class FakePhotoFileLinks:
    """`linkFile` e `unlinkFile` controlados pelos testes (TASK-ORG-022)."""

    available: bool = True
    missing_files: set[str] = field(default_factory=set)
    calls: list[tuple[str, str, str]] = field(default_factory=list)

    def link(self, file_id: str, property_id: str) -> None:
        self._call("link", file_id, property_id)

    def unlink(self, file_id: str, property_id: str) -> None:
        self._call("unlink", file_id, property_id)

    def _call(self, operation: str, file_id: str, property_id: str) -> None:
        self.calls.append((operation, file_id, property_id))
        if not self.available:
            raise PhotoFileLinkError(FILES_API_UNAVAILABLE)
        if operation == "link" and file_id in self.missing_files:
            raise PhotoFileLinkError(FILE_NOT_FOUND)


@dataclass
class ServiceContext:
    service: PropertyService
    repository: InMemoryPropertyRepository
    audit: InMemoryAuditTrail
    counter: FakeCollaboratorCounter
    files: FakePhotoUrlResolver
    links: FakePhotoFileLinks
    property_job_titles: FakePropertyJobTitles
    job_titles: InMemoryJobTitleRepository
    canceller: FakeInvitationCanceller
    failure_log: RecordingCancellationFailureLog
    sector_managers: InMemoryPropertySectorManagerRepository
    history: InMemoryHistoryRepository
    history_names: HistoryNames


def principal_with(*codes: str, user_id: str = "user-1") -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


ADMIN = principal_with(PROPERTIES_READ, PROPERTIES_CREATE, PROPERTIES_UPDATE)


def property_data(**overrides: object) -> PropertyData:
    values: dict[str, object] = {
        "name": "Rede Andrade Curitiba",
        "document": "46905193000120",
        "type": PropertyType.HOTEL,
        "status": PropertyStatus.ACTIVE,
        "state_code": "PR",
        "city": "Curitiba",
        "zip_code": "80000100",
        "address_line": "Avenida Central, 120 — Centro",
        "managers": P1_MANAGERS,
    }
    values.update(overrides)
    return PropertyData(**values)  # type: ignore[arg-type]


def property_update(**overrides: object) -> PropertyUpdate:
    """Dados de edicao equivalentes a property_data(), sem o tipo (ADR-017) e sem a
    situacao, que muda so por inativar e reativar (ADR-037)."""

    data = property_data()
    values = {item.name: getattr(data, item.name) for item in fields(data)}
    del values["type"]
    del values["status"]
    values.update(overrides)
    return PropertyUpdate(**values)  # type: ignore[arg-type]


def build_context(user_lookup: object | None = None) -> ServiceContext:
    audit = InMemoryAuditTrail()
    canceller = FakeInvitationCanceller()
    failure_log = RecordingCancellationFailureLog()
    history = InMemoryHistoryRepository()
    history_names = HistoryNames()
    sector_managers = InMemoryPropertySectorManagerRepository(history)
    repository = InMemoryPropertyRepository(sector_managers=sector_managers, history=history)
    counter = FakeCollaboratorCounter()
    files = FakePhotoUrlResolver()
    links = FakePhotoFileLinks()
    property_job_titles = FakePropertyJobTitles()
    job_titles = InMemoryJobTitleRepository()
    sequence = iter(range(1, 1000))
    service = PropertyService(
        repository=repository,
        code_sequence=InMemoryCodeSequence(),
        collaborator_counter=counter,
        audit_trail=audit,
        history_recorder=history_recorder(history_names),
        photo_url_resolver=files,
        photo_file_links=links,
        cancellations=build_cancellations(audit, canceller, failure_log),
        job_titles_reader=property_job_titles,
        job_titles=job_titles,
        user_lookup=user_lookup,  # type: ignore[arg-type]
        sector_managers=sector_managers,
        property_id_factory=lambda: f"property-{next(sequence)}",
        audit_event_id_factory=lambda: f"audit-{next(sequence)}",
        clock=lambda: FIXED_NOW,
    )
    return ServiceContext(
        service=service,
        repository=repository,
        audit=audit,
        counter=counter,
        files=files,
        links=links,
        property_job_titles=property_job_titles,
        job_titles=job_titles,
        canceller=canceller,
        failure_log=failure_log,
        sector_managers=sector_managers,
        history=history,
        history_names=history_names,
    )


def update_current(
    ctx: ServiceContext,
    principal: Principal,
    property_id: str,
    changes: PropertyUpdate,
    **kwargs: object,
):
    """Edita com o If-Match igual a versao atual, como o cliente que acabou de ler."""

    current = ctx.repository.get_by_id(property_id)
    version = current.version if current is not None else 1

    return ctx.service.update(principal, property_id, changes, expected_version=version, **kwargs)


def inactivate_current(
    ctx: ServiceContext,
    principal: Principal,
    property_id: str,
    **kwargs: object,
):
    """Inativa com o If-Match igual a versao atual, como o cliente que acabou de ler."""

    current = ctx.repository.get_by_id(property_id)
    version = current.version if current is not None else 1

    return ctx.service.inactivate(principal, property_id, expected_version=version, **kwargs)
