from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from fastapi.testclient import TestClient
from history_support import HistoryNames, history_recorder
from invitation_cancellation_support import build_cancellations
from users_api_official_link_stub import OfficialLinkStub

from org_api.api.dependencies import (
    get_audit_trail,
    get_collaborator_aggregates,
    get_collaborator_counter,
    get_history_reader,
    get_history_recorder,
    get_invitation_cancellations,
    get_job_title_repository,
    get_official_link_reader,
    get_permission_resolver,
    get_photo_file_links,
    get_photo_url_resolver,
    get_property_code_sequence,
    get_property_job_titles_reader,
    get_property_repository,
    get_property_sector_manager_repository,
    get_property_type_sector_repository,
    get_property_user_links,
    get_sector_code_sequence,
    get_sector_collaborator_counter,
    get_sector_job_title_repository,
    get_sector_link_counter,
    get_sector_link_inspector,
    get_sector_repository,
    get_structure_link_counter,
    get_user_lookup,
)
from org_api.application.errors import DependencyForbiddenError
from org_api.application.ports.collaborator_aggregates import (
    JobTitleLinkCount,
    JobTitlePreview,
    UserPreview,
)
from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
    PropertyLinkCount,
)
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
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
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.application.ports.property_user_links import (
    PropertyUserLink,
    PropertyUserLinkPage,
    PropertyUserLinksUnavailableError,
)
from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCountUnavailableError,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.sector_link_inspector import SectorBlockingLinks
from org_api.application.ports.structure_link_counter import StructureLinkCount
from org_api.application.ports.user_lookup import (
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    USERS_LINKS_READ,
    USERS_PERSONAL_DATA_READ,
    GrantedPermission,
    Principal,
)
from org_api.domain.search_text import normalize_search_text
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryHistoryRepository,
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    InMemoryPropertySectorManagerRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorJobTitleRepository,
    InMemorySectorRepository,
)
from org_api.main import app

ADMIN_TOKEN = "token-admin"
READER_TOKEN = "token-leitura"
SCOPED_TOKEN = "token-escopo-propriedade"
INVALID_TOKEN = "token-invalido"
UNAVAILABLE_TOKEN = "token-indisponivel"
PASSWORD_CHANGE_TOKEN = "token-senha-temporaria"
WITHOUT_PROPERTY_READ_TOKEN = "token-sem-leitura-de-propriedade"
PERSONAL_DATA_TOKEN = "token-dados-pessoais"
# Administrador com `structures.propertySectorManagers.update` (SPEC-009, ADR-036).
SECTOR_MANAGERS_TOKEN = "token-responsaveis-do-setor"
# Quem substitui os setores de um tipo (ADR-017), para os efeitos da SPEC-009 (D7).
TYPE_SECTORS_TOKEN = "token-setores-do-tipo"
SCOPED_PERSONAL_DATA_TOKEN = "token-dados-pessoais-com-escopo"


@dataclass
class ContractPermissionResolver:
    """Substitui a Auth API: cada token representa um cenario de autorizacao."""

    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        self.calls.append((access_token, correlation_id))

        if access_token == INVALID_TOKEN:
            raise AccessTokenRejectedError
        if access_token == UNAVAILABLE_TOKEN:
            raise PermissionResolutionUnavailableError
        if access_token == PASSWORD_CHANGE_TOKEN:
            raise PasswordChangeRequiredError
        if access_token == ADMIN_TOKEN:
            return _principal(
                "admin-1",
                PROPERTIES_READ,
                PROPERTIES_CREATE,
                PROPERTIES_UPDATE,
                SECTORS_READ,
                SECTORS_CREATE,
                SECTORS_UPDATE,
                USERS_LINKS_READ,
            )
        if access_token == SECTOR_MANAGERS_TOKEN:
            return _principal(
                "admin-setor-1", PROPERTIES_READ, SECTORS_READ, PROPERTY_SECTOR_MANAGERS_UPDATE
            )
        if access_token == TYPE_SECTORS_TOKEN:
            return _principal("admin-tipos-1", SECTORS_READ, PROPERTY_TYPES_SECTORS_UPDATE)
        if access_token == READER_TOKEN:
            return _principal("reader-1", PROPERTIES_READ, SECTORS_READ)
        if access_token == WITHOUT_PROPERTY_READ_TOKEN:
            return _principal("sectors-1", SECTORS_READ)
        if access_token == PERSONAL_DATA_TOKEN:
            return _principal("rh-1", PROPERTIES_READ, USERS_PERSONAL_DATA_READ)
        if access_token == SCOPED_PERSONAL_DATA_TOKEN:
            return Principal(
                user_id="rh-escopo-1",
                permissions=(
                    GrantedPermission(PROPERTIES_READ),
                    GrantedPermission(USERS_PERSONAL_DATA_READ, scope="property"),
                ),
            )
        if access_token == SCOPED_TOKEN:
            return Principal(
                user_id="scoped-1",
                permissions=(
                    GrantedPermission(PROPERTIES_READ),
                    GrantedPermission(PROPERTIES_UPDATE, scope="property"),
                ),
            )

        raise AccessTokenRejectedError


@dataclass
class ContractCollaboratorCounter:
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
class ContractAggregates:
    """Contagens por cargo e previas do Servico de Usuarios simulado (SPEC-011).

    `failure` e a excecao levantada: indisponivel ou fora do alcance.
    """

    job_titles: dict[str, tuple[int, int]] = field(default_factory=dict)
    previews: dict[str, tuple[UserPreview, ...]] = field(default_factory=dict)
    failure: type[Exception] | None = None
    calls: list[tuple[str, tuple[str, ...], str | None]] = field(default_factory=list)

    def count_by_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, JobTitleLinkCount]:
        self._record("counts", job_title_ids, sector_id)

        return {
            job_title_id: JobTitleLinkCount(*self.job_titles.get(job_title_id, (0, 0)))
            for job_title_id in job_title_ids
        }

    def preview_job_title(self, job_title_id: str) -> JobTitlePreview:
        self._record("jobTitle", [job_title_id], None)

        return JobTitlePreview(items=(), total_count=0)

    def preview_properties(
        self, property_ids: Sequence[str]
    ) -> dict[str, tuple[UserPreview, ...]]:
        self._record("properties", property_ids, None)

        return {
            property_id: self.previews[property_id]
            for property_id in property_ids
            if property_id in self.previews
        }

    def _record(self, kind: str, ids: Sequence[str], sector_id: str | None) -> None:
        self.calls.append((kind, tuple(ids), sector_id))
        if self.failure is not None:
            raise self.failure


@dataclass
class ContractSectorCollaboratorCounter:
    """Colaboradores por setor do Servico de Usuarios simulado (TASK-ORG-026)."""

    counts: dict[str, int] = field(default_factory=dict)
    available: bool = True
    calls: list[list[str]] = field(default_factory=list)

    def count_by_sector(self, sector_ids: Sequence[str]) -> dict[str, int]:
        self.calls.append(list(sector_ids))
        if not self.available:
            raise SectorCollaboratorCountUnavailableError

        return {sector_id: self.counts.get(sector_id, 0) for sector_id in sector_ids}


@dataclass
class ContractPropertyJobTitles:
    """Cargos por propriedade do Servico de Usuarios simulado (TASK-ORG-010)."""

    job_titles: dict[str, tuple[str, ...]] = field(default_factory=dict)
    available: bool = True
    calls: list[list[str]] = field(default_factory=list)

    def job_title_ids_by_property(self, property_ids: Sequence[str]) -> dict[str, tuple[str, ...]]:
        self.calls.append(list(property_ids))
        if not self.available:
            raise PropertyJobTitlesUnavailableError

        return {property_id: self.job_titles.get(property_id, ()) for property_id in property_ids}


@dataclass
class ContractPropertyUserLinks:
    """`listPropertyUserLinks` do Servico de Usuarios simulado (TASK-ORG-056).

    Pagina os vinculos de cada propriedade como o servico: na ordem dada e com a ultima
    pagina quando `page` passa dela.
    """

    links: dict[str, list[PropertyUserLink]] = field(default_factory=dict)
    available: bool = True
    # Permissao exigida num 403 do Servico de Usuarios (SPEC-020, D6).
    forbidden: str | None = None
    calls: list[tuple[str, int, int]] = field(default_factory=list)
    # `sectorId` e `search` de cada consulta (SPEC-009, D5).
    filters: list[tuple[str | None, str | None]] = field(default_factory=list)

    def list_links(
        self,
        property_id: str,
        page: int,
        page_size: int,
        sector_id: str | None = None,
        search: str | None = None,
    ) -> PropertyUserLinkPage:
        self.calls.append((property_id, page, page_size))
        self.filters.append((sector_id, search))
        if self.forbidden is not None:
            raise PropertyUserLinksUnavailableError from DependencyForbiddenError(self.forbidden)
        if not self.available:
            raise PropertyUserLinksUnavailableError

        wanted = normalize_search_text(search) if search else ""
        items = [
            link
            for link in self.links.get(property_id, [])
            if (sector_id is None or link.sector_id == sector_id)
            and (not wanted or wanted in normalize_search_text(link.name or ""))
        ]
        total_pages = max(1, -(-len(items) // page_size))
        page = min(page, total_pages)
        start = (page - 1) * page_size

        return PropertyUserLinkPage(
            items=tuple(items[start : start + page_size]),
            page=page,
            page_size=page_size,
            total_items=len(items),
            total_pages=total_pages,
        )


_WRITE_PATH = re.compile(r"^/api/v1/properties/(?P<id>[^/]+)(/inactivate)?$")


class ClientQueLeAVersao(TestClient):
    """Cliente que age como a tela: antes de editar ou inativar, usa o `ETag` que leu.

    Os testes que verificam o `If-Match` usam o `raw_client`, que nao completa nada.
    """

    repository: InMemoryPropertyRepository

    def request(self, method, url, **kwargs):  # type: ignore[no-untyped-def]
        headers = dict(kwargs.get("headers") or {})
        match = _WRITE_PATH.match(str(url))
        writes = (method == "PUT" and match is not None) or (
            method == "POST" and str(url).endswith("/inactivate") and match is not None
        )
        if writes and "If-Match" not in headers and match is not None:
            current = self.repository.get_by_id(match.group("id"))
            if current is not None:
                headers["If-Match"] = f'"v{current.version}"'
                kwargs["headers"] = headers

        return super().request(method, url, **kwargs)


# Usuarios `active` com `structures.properties.manage` nos testes (TASK-ORG-023).
DEFAULT_MANAGER_CANDIDATES = ("user-10", "user-20", "user-30")


@dataclass
class ContractManagerCandidates:
    """Servico de Usuarios simulado para os responsaveis da propriedade.

    `search` substitui `listPropertyManagerCandidates` (`listPropertyManagers`), e
    `lookup` substitui `lookupUsersByIds`, na conferencia dos responsaveis e nos nomes da
    leitura (SPEC-013, research D3 e D4). `known_ids` sao os usuarios que existem, mesmo
    sem ser candidatos; `scoped` mapeia o candidato so com escopo a propriedade do
    vinculo (SPEC-020).
    """

    candidate_ids: list[str] = field(default_factory=lambda: list(DEFAULT_MANAGER_CANDIDATES))
    available: bool = True
    calls: list[tuple[str | None, int]] = field(default_factory=list)
    # `propertyId` de cada busca (SPEC-020, D7).
    property_ids: list[str | None] = field(default_factory=list)
    known_ids: list[str] = field(default_factory=lambda: ["user-90"])
    without_name: set[str] = field(default_factory=set)
    scoped: dict[str, str] = field(default_factory=dict)
    lookup_available: bool = True
    lookup_calls: list[tuple[tuple[str, ...], str | None]] = field(default_factory=list)
    # Colaboradores de cada par (propriedade, setor), para `sectorCollaborator` (SPEC-009).
    sector_collaborators: dict[tuple[str, str], set[str]] = field(default_factory=dict)
    inactive_ids: set[str] = field(default_factory=set)
    # Consultas com `sectorId`: a conferencia de quem entra na lista do setor.
    sector_lookup_calls: list[tuple[tuple[str, ...], str | None, str]] = field(
        default_factory=list
    )
    # Vinculo oficial (`propertyId`, `jobTitleId`) de cada usuario, devolvido na consulta e
    # na busca (SPEC-013, research D10).
    links: dict[str, tuple[str | None, str | None]] = field(default_factory=dict)

    def lookup(
        self,
        user_ids: Sequence[str],
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Mapping[str, UserLookupItem]:
        if sector_id is None:
            self.lookup_calls.append((tuple(user_ids), property_id))
        else:
            self.sector_lookup_calls.append((tuple(user_ids), property_id, sector_id))
        if not self.available or not self.lookup_available:
            raise UserLookupUnavailableError

        collaborators = self.sector_collaborators.get((property_id or "", sector_id or ""), set())
        existing = (
            set(self.candidate_ids)
            | set(self.known_ids)
            | set(self.scoped)
            | {user_id for ids in self.sector_collaborators.values() for user_id in ids}
            | self.inactive_ids
        )

        return {
            user_id: UserLookupItem(
                id=user_id,
                name=None if user_id in self.without_name else f"Responsável {user_id}",
                manager_candidate=self._is_candidate(user_id, property_id),
                status="inactive" if user_id in self.inactive_ids else "active",
                sector_collaborator=(user_id in collaborators) if sector_id is not None else None,
                property_id=self.links.get(user_id, (None, None))[0],
                job_title_id=self.links.get(user_id, (None, None))[1],
            )
            for user_id in user_ids
            if user_id in existing
        }

    def _is_candidate(self, user_id: str, property_id: str | None) -> bool:
        if user_id in self.scoped:
            return property_id is not None and self.scoped[user_id] == property_id
        return user_id in self.candidate_ids

    def search(
        self, query: str | None, limit: int, property_id: str | None = None
    ) -> Sequence[PropertyManager]:
        self.calls.append((query, limit))
        self.property_ids.append(property_id)
        if not self.available:
            raise PropertyManagerDirectoryUnavailableError

        return tuple(
            PropertyManager(
                id=user_id,
                name=f"Responsável {user_id}",
                property_id=self.links.get(user_id, (None, None))[0],
                job_title_id=self.links.get(user_id, (None, None))[1],
            )
            for user_id in self.candidate_ids[:limit]
        )


class ContractStructureLinkCounter:
    """Setores e cargos sem usuarios nem convites: nada impede as operacoes da estrutura."""

    def count_sector(self, sector_id: str) -> StructureLinkCount:
        del sector_id
        return StructureLinkCount(0, 0)

    def count_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> dict[str, StructureLinkCount]:
        del sector_id
        return {job_title_id: StructureLinkCount(0, 0) for job_title_id in job_title_ids}


@dataclass
class ContractSectorLinkCounter:
    """`countSectorUserLinks` do Servico de Usuarios simulado (SPEC-009, D6).

    O par sem contagem informada tem zero colaboradores e zero convites.
    """

    counts: dict[tuple[str, str], SectorLinkCount] = field(default_factory=dict)
    available: bool = True
    calls: list[tuple[tuple[str, ...], tuple[str, ...]]] = field(default_factory=list)

    def count(
        self, sector_ids: Sequence[str], property_ids: Sequence[str]
    ) -> dict[tuple[str, str], SectorLinkCount]:
        self.calls.append((tuple(sector_ids), tuple(property_ids)))
        if not self.available:
            raise SectorLinkCountUnavailableError

        return {
            (sector_id, property_id): self.counts.get(
                (sector_id, property_id), SectorLinkCount(0, 0)
            )
            for sector_id in sector_ids
            for property_id in property_ids
        }


@dataclass
class ContractSectorLinkInspector:
    """Vinculos do setor nos testes, no lugar das fontes que ainda nao existem."""

    links: dict[str, SectorBlockingLinks] = field(default_factory=dict)

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks:
        return self.links.get(sector_id, SectorBlockingLinks())


@dataclass
class ContractPhotoUrlResolver:
    """Substitui o Servico de Arquivos: emite uma URL de leitura por `photoFileId`."""

    available: bool = True
    calls: list[str] = field(default_factory=list)

    def resolve_read_url(self, file_id: str) -> str | None:
        self.calls.append(file_id)
        if not self.available:
            raise PhotoUrlUnavailableError

        return photo_url_for(file_id)


@dataclass
class ContractPhotoFileLinks:
    """Substitui `linkFile` e `unlinkFile` do Servico de Arquivos (TASK-ORG-022)."""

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


def photo_url_for(file_id: str) -> str:
    return f"https://armazenamento.exemplo.com/arquivos/{file_id}?assinatura=exemplo"


@dataclass
class ContractContext:
    client: TestClient
    raw_client: TestClient
    resolver: ContractPermissionResolver
    counter: ContractCollaboratorCounter
    files: ContractPhotoUrlResolver
    links: ContractPhotoFileLinks
    repository: InMemoryPropertyRepository
    audit: InMemoryAuditTrail
    sector_repository: InMemorySectorRepository
    sector_links: ContractSectorLinkInspector
    type_sectors: InMemoryPropertyTypeSectorRepository
    property_job_titles: ContractPropertyJobTitles
    job_titles: InMemoryJobTitleRepository
    sector_collaborators: ContractSectorCollaboratorCounter
    aggregates: ContractAggregates = field(default_factory=ContractAggregates)
    managers: ContractManagerCandidates = field(default_factory=ContractManagerCandidates)
    user_links: ContractPropertyUserLinks = field(default_factory=ContractPropertyUserLinks)
    sector_link_counts: ContractSectorLinkCounter = field(
        default_factory=ContractSectorLinkCounter
    )
    sector_managers: InMemoryPropertySectorManagerRepository = field(
        default_factory=InMemoryPropertySectorManagerRepository
    )
    sector_job_titles: InMemorySectorJobTitleRepository = field(
        default_factory=InMemorySectorJobTitleRepository
    )
    # Historico dividido pelos repositorios e os nomes gravados nele (SPEC-012).
    history: InMemoryHistoryRepository = field(default_factory=InMemoryHistoryRepository)
    history_names: HistoryNames = field(default_factory=HistoryNames)

    def headers(self, token: str = ADMIN_TOKEN) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def create(self, **overrides: Any) -> dict[str, Any]:
        response = self.client.post(
            "/api/v1/properties",
            json=property_body(**overrides),
            headers=self.headers(),
        )
        assert response.status_code == 201, response.text
        return response.json()["data"]


def property_body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Rede Andrade Curitiba",
        "document": "46905193000120",
        "type": "hotel",
        "zipCode": "80000100",
        "stateCode": "PR",
        "city": "Curitiba",
        "addressLine": "Avenida Central, 120 — Centro",
        "managers": [{"id": "user-10", "primary": True}],
        "phone": "41999990001",
        "email": "ana.prado@exemplo.com",
    }
    body.update(overrides)
    return body


def property_update_body(**overrides: Any) -> dict[str, Any]:
    """Corpo da edicao: o do cadastro sem `type`, imutavel depois dele (ADR-017)."""

    body = property_body(**overrides)
    body.pop("type", None)
    return body


def _principal(user_id: str, *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


def contract_context() -> Iterator[ContractContext]:
    resolver = ContractPermissionResolver()
    counter = ContractCollaboratorCounter()
    files = ContractPhotoUrlResolver()
    links = ContractPhotoFileLinks()
    audit = InMemoryAuditTrail()
    history = InMemoryHistoryRepository()
    history_names = HistoryNames()
    recorder = history_recorder(history_names)
    sector_managers = InMemoryPropertySectorManagerRepository(history)
    repository = InMemoryPropertyRepository(sector_managers=sector_managers, history=history)
    sector_repository = InMemorySectorRepository(history=history)
    type_sectors = InMemoryPropertyTypeSectorRepository(
        sector_repository, properties=repository, sector_managers=sector_managers, history=history
    )
    sector_links = ContractSectorLinkInspector()
    property_job_titles = ContractPropertyJobTitles()
    job_titles = InMemoryJobTitleRepository(history=history)
    sector_collaborators = ContractSectorCollaboratorCounter()
    managers = ContractManagerCandidates()
    aggregates = ContractAggregates()
    user_links = ContractPropertyUserLinks()
    sector_link_counts = ContractSectorLinkCounter()
    sector_job_titles = InMemorySectorJobTitleRepository(sector_repository, job_titles, history)

    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    # Vinculo de quem chama, para o escopo `property` (SPEC-020): stub sem rede.
    app.dependency_overrides[get_official_link_reader] = lambda: OfficialLinkStub()
    app.dependency_overrides[get_sector_collaborator_counter] = lambda: sector_collaborators
    app.dependency_overrides[get_collaborator_counter] = lambda: counter
    app.dependency_overrides[get_photo_url_resolver] = lambda: files
    app.dependency_overrides[get_photo_file_links] = lambda: links
    app.dependency_overrides[get_property_repository] = lambda: repository
    # Uma sequencia por teste, para que o primeiro cadastro de cada um seja PRO-0001.
    code_sequence = InMemoryCodeSequence()
    app.dependency_overrides[get_property_code_sequence] = lambda: code_sequence
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_sector_repository] = lambda: sector_repository
    # Uma sequencia por teste, para que o primeiro setor de cada um seja SET-0001.
    sector_codes = InMemoryCodeSequence()
    app.dependency_overrides[get_sector_code_sequence] = lambda: sector_codes
    app.dependency_overrides[get_property_type_sector_repository] = lambda: type_sectors
    app.dependency_overrides[get_sector_link_inspector] = lambda: sector_links
    app.dependency_overrides[get_property_job_titles_reader] = lambda: property_job_titles
    app.dependency_overrides[get_job_title_repository] = lambda: job_titles
    app.dependency_overrides[get_user_lookup] = lambda: managers
    app.dependency_overrides[get_collaborator_aggregates] = lambda: aggregates
    app.dependency_overrides[get_history_recorder] = lambda: recorder
    app.dependency_overrides[get_history_reader] = lambda: history
    app.dependency_overrides[get_property_user_links] = lambda: user_links
    # Cancelamento dos convites ao concluir (SPEC-010): sem convites e sem rede.
    cancellations = build_cancellations(audit)
    app.dependency_overrides[get_invitation_cancellations] = lambda: cancellations
    app.dependency_overrides[get_sector_link_counter] = lambda: sector_link_counts
    app.dependency_overrides[get_structure_link_counter] = lambda: ContractStructureLinkCounter()
    app.dependency_overrides[get_property_sector_manager_repository] = lambda: sector_managers
    app.dependency_overrides[get_sector_job_title_repository] = lambda: sector_job_titles

    client = ClientQueLeAVersao(app)
    client.repository = repository

    try:
        yield ContractContext(
            client=client,
            raw_client=TestClient(app),
            resolver=resolver,
            counter=counter,
            files=files,
            links=links,
            repository=repository,
            audit=audit,
            sector_repository=sector_repository,
            type_sectors=type_sectors,
            sector_links=sector_links,
            property_job_titles=property_job_titles,
            job_titles=job_titles,
            sector_collaborators=sector_collaborators,
            managers=managers,
            aggregates=aggregates,
            user_links=user_links,
            sector_link_counts=sector_link_counts,
            sector_managers=sector_managers,
            sector_job_titles=sector_job_titles,
            history=history,
            history_names=history_names,
        )
    finally:
        app.dependency_overrides.clear()
