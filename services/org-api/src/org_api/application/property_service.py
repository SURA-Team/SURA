"""Casos de uso de cadastro e manutencao de propriedades (FEAT-ORG-001)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    InvalidStatusChangeError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyAlreadyExistsError,
    PropertyHasLinkedUsersError,
    PropertyManagerNotAllowedError,
    PropertyManagerNotEligibleError,
    PropertyManagerRequiredError,
    PropertyNotFoundError,
    raise_forbidden_from,
)
from org_api.application.pagination import Slice, paginate
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.collaborator_counter import (
    CollaboratorCounter,
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.photo_file_links import (
    PhotoFileLinkError,
    PhotoFileLinks,
)
from org_api.application.ports.photo_url_resolver import (
    PhotoUrlResolver,
    PhotoUrlUnavailableError,
)
from org_api.application.ports.property_job_titles import (
    PropertyJobTitlesReader,
    PropertyJobTitlesUnavailableError,
)
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectory,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.application.ports.property_repository import (
    PropertyQuery,
    PropertyRepository,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.property_user_links import (
    PropertyUserLink,
    PropertyUserLinks,
    PropertyUserLinksUnavailableError,
)
from org_api.application.ports.sector_catalog import SectorCatalog, SectorRef
from org_api.application.scope_checks import resolve_property_reach
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.brazilian_states import states_of_region
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    USERS_PERSONAL_DATA_READ,
    Principal,
)
from org_api.domain.property import (
    Property,
    PropertyAlreadyInactiveError,
    PropertyData,
    PropertyNotInactiveError,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
    format_property_code,
)
from org_api.domain.search_text import document_digits, normalize_search_text

PROPERTY_RESOURCE_TYPE = "property"
# Maior `limit` de `listPropertyManagerCandidates` no contrato de Usuarios.
MANAGER_CANDIDATES_LIMIT = 50


@dataclass(frozen=True, slots=True)
class PropertyView:
    """Propriedade com os dados que vem de fora do cadastro.

    `collaborators_count` e `job_titles_count` sao None quando o Servico de Usuarios nao
    responde, e `photo_url` e None sem foto ou quando o Servico de Arquivos nao a resolve.
    `sectors` e None na listagem, que pode omiti-los (schema `Property`). `manager_name` e
    None na listagem, sem responsavel ou quando o nome nao foi encontrado.
    """

    property: Property
    collaborators_count: int | None
    job_titles_count: int | None = None
    photo_url: str | None = None
    sectors: tuple[SectorRef, ...] | None = None
    manager_name: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyListResult:
    """Pagina de propriedades no formato de `Pagination` do contrato."""

    items: tuple[PropertyView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


@dataclass(frozen=True, slots=True)
class LinkedUserView:
    """Colaborador vinculado (`LinkedUser`); `email` e None sem `users.personalData.read`."""

    user_id: str
    sector: SectorRef
    name: str | None = None
    email: str | None = None


@dataclass(frozen=True, slots=True)
class LinkedUserListResult:
    """Pagina de colaboradores vinculados, com a paginacao do Servico de Usuarios."""

    items: tuple[LinkedUserView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def _new_property_id() -> str:
    return f"property-{uuid4()}"


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class PropertyService:
    """Orquestra autorizacao, regras, persistencia e auditoria das propriedades."""

    def __init__(
        self,
        repository: PropertyRepository,
        code_sequence: CodeSequence,
        collaborator_counter: CollaboratorCounter,
        audit_trail: AuditTrail,
        photo_url_resolver: PhotoUrlResolver,
        photo_file_links: PhotoFileLinks,
        job_titles_reader: PropertyJobTitlesReader | None = None,
        job_titles: JobTitleRepository | None = None,
        manager_directory: PropertyManagerDirectory | None = None,
        type_sectors: PropertyTypeSectorRepository | None = None,
        sector_catalog: SectorCatalog | None = None,
        user_links: PropertyUserLinks | None = None,
        official_links: OfficialLinkReader | None = None,
        property_id_factory: Callable[[], str] = _new_property_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._code_sequence = code_sequence
        self._collaborator_counter = collaborator_counter
        self._audit_trail = audit_trail
        self._photo_url_resolver = photo_url_resolver
        self._photo_file_links = photo_file_links
        self._job_titles_reader = job_titles_reader
        self._job_titles = job_titles
        self._manager_directory = manager_directory
        self._type_sectors = type_sectors
        self._sector_catalog = sector_catalog
        self._user_links = user_links
        self._official_links = official_links
        self._property_id_factory = property_id_factory
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def create(
        self,
        principal: Principal,
        data: PropertyData,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Cadastra uma propriedade com CNPJ inedito e codigo interno gerado (`RN-ORG-02`).

        A situacao `inactive` e recusada antes, na validacao da entrada (`RN-ORG-199`).
        """

        _require(principal, PROPERTIES_CREATE)

        if self._repository.get_by_document(data.document) is not None:
            raise PropertyAlreadyExistsError

        candidates = self._ensure_manager_candidate(data.manager_id)

        now = self._clock()
        prop = Property(
            property_id=self._property_id_factory(),
            code=format_property_code(self._code_sequence.next_value()),
            data=data,
            created_at=now,
            updated_at=now,
        )
        self._repository.save(prop)
        self._audit(AuditAction.PROPERTY_CREATED, prop, principal, correlation_id)
        self._sync_photo_links(None, prop, principal, correlation_id)

        return self._view(prop, candidates)

    def update(
        self,
        principal: Principal,
        property_id: str,
        changes: PropertyUpdate,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Substitui os dados editaveis de uma propriedade, preservando o tipo.

        `expected_version` e a versao do `If-Match`; None quando o header nao veio
        (HTTP 428). Se ela nao e a versao atual, a edicao e recusada (HTTP 412, ADR-017).

        `managerId` e obrigatorio (HTTP 400), exceto na propriedade inativa, que fica sem
        responsavel (`RN-ORG-21`), por decisao de Eduardo Kipper de 2026-11-05. Na
        propriedade inativa, um `managerId` informado e recusado (HTTP 400): para definir
        um responsavel, a propriedade e reativada (decisao de 2026-11-06).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        data = changes.apply_to(current.data)
        _ensure_status_change_allowed(current.status, data.status)
        if data.manager_id is None and not current.is_inactive:
            raise PropertyManagerRequiredError
        if data.manager_id is not None and current.is_inactive:
            raise PropertyManagerNotAllowedError

        owner = self._repository.get_by_document(data.document)
        if owner is not None and owner.property_id != current.property_id:
            raise PropertyAlreadyExistsError

        candidates = None
        if data.manager_id != current.data.manager_id:
            # So o responsavel novo e conferido: manter o atual nao depende do Servico de
            # Usuarios (TASK-ORG-023).
            candidates = self._ensure_manager_candidate(data.manager_id, property_id)

        updated = current.with_data(data, updated_at=self._clock())
        self._repository.save(updated)
        self._audit(AuditAction.PROPERTY_UPDATED, updated, principal, correlation_id)
        self._sync_photo_links(current.data.photo_file_id, updated, principal, correlation_id)

        return self._view(updated, candidates)

    def inactivate(
        self,
        principal: Principal,
        property_id: str,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Inativa a propriedade sem usuarios de vinculo ativo (`RN-ORG-13`).

        Sem resposta do Servico de Usuarios, a inativacao e impedida (fail closed).
        Convites pendentes (`RN-ORG-16`) ainda nao bloqueiam: falta a contagem nos contratos.
        Exige o `If-Match` (HTTP 428) com a versao atual (HTTP 412, ADR-017).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        if current.is_inactive:
            raise PropertyAlreadyInactiveError

        try:
            # A inativacao decide uma escrita (RN-ORG-13), entao nao pode usar a contagem em cache.
            counts = self._collaborator_counter.count_active_collaborators(
                [property_id], use_cache=False
            )
        except CollaboratorCountUnavailableError as exc:
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        linked_users = counts[property_id]

        if linked_users > 0:
            raise PropertyHasLinkedUsersError(linked_users)

        inactive = current.inactivate(updated_at=self._clock())
        self._repository.save(inactive)
        self._audit(
            AuditAction.PROPERTY_INACTIVATED,
            inactive,
            principal,
            correlation_id,
            metadata=_ended_manager_metadata(current, inactive),
        )

        return PropertyView(
            property=inactive,
            collaborators_count=0,
            job_titles_count=self._count_job_titles_or_none([inactive.property_id]).get(
                inactive.property_id
            ),
            photo_url=self._resolve_photo_urls([inactive]).get(inactive.property_id),
            sectors=self._type_sector_refs(inactive),
        )

    def activate(
        self,
        principal: Principal,
        property_id: str,
        manager_id: str,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Reativa a propriedade inativa como `active`, com o responsavel informado
        (`activateProperty`, TASK-ORG-023).

        Exige `structures.properties.update` e o `If-Match` com a versao atual (ADR-017).
        A propriedade `active` ou em `implementation` e recusada com
        `PROPERTY_NOT_INACTIVE`. Vinculos, responsabilidades e convites encerrados na
        inativacao nao voltam (`RN-ORG-27` a `RN-ORG-29`).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        if not current.is_inactive:
            raise PropertyNotInactiveError

        candidates = self._ensure_manager_candidate(manager_id, property_id)
        active = current.activate(manager_id, updated_at=self._clock())
        self._repository.save(active)
        self._audit(AuditAction.PROPERTY_ACTIVATED, active, principal, correlation_id)

        return self._view(active, candidates)

    def get(self, principal: Principal, property_id: str) -> PropertyView:
        """Consulta uma propriedade, inclusive inativa.

        Com `structures.properties.read` so com escopo, so a propriedade do vinculo: outro
        identificador, exista ou nao, responde 403, antes de ler o banco (SPEC-020, D3;
        DEC-016, q1).
        """

        self._require_property(principal, property_id)

        return self._view(self._get_existing(property_id))

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: PropertyStatus | None = None,
        search: str | None = None,
        property_type: PropertyType | None = None,
        region: str | None = None,
        sort_by: ListSortBy = ListSortBy.NAME,
        descending: bool = False,
    ) -> PropertyListResult:
        """Lista as propriedades, paginadas, ordenadas por nome e ascendentes por padrao.

        Sem `status`, as propriedades inativas nao aparecem; com `inactive`, so elas
        aparecem (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-169`). A busca procura o nome ou o
        CNPJ, sem diferenciar caixa, acento e mascara. Pagina alem da ultima devolve a
        ultima, como o parametro `page` do contrato.
        """

        reach = resolve_property_reach(principal, PROPERTIES_READ, self._official_links)
        # Com escopo, so a propriedade do vinculo, na pagina e no total (D4).
        property_ids = None if reach.unrestricted else (reach.property_id or "",)

        search_text = normalize_search_text(search) if search else ""

        def fetch(offset: int, limit: int) -> Slice[Property]:
            result = self._repository.list_page(
                PropertyQuery(
                    status=status,
                    search_text=search_text or None,
                    document_digits=document_digits(search) if search_text and search else None,
                    property_type=property_type,
                    state_codes=states_of_region(region) if region else None,
                    sort_by=sort_by,
                    descending=descending,
                    offset=offset,
                    limit=limit,
                    property_ids=property_ids,
                )
            )

            return Slice(items=result.items, total_items=result.total_items)

        paged = paginate(fetch, page, page_size)
        property_ids = [prop.property_id for prop in paged.items]
        counts = self._count_collaborators_or_none(property_ids)
        job_titles_counts = self._count_job_titles_or_none(property_ids)
        photo_urls = self._resolve_photo_urls(paged.items)

        return PropertyListResult(
            items=tuple(
                PropertyView(
                    property=prop,
                    collaborators_count=counts.get(prop.property_id),
                    job_titles_count=job_titles_counts.get(prop.property_id),
                    photo_url=photo_urls.get(prop.property_id),
                )
                for prop in paged.items
            ),
            page=paged.page,
            page_size=paged.page_size,
            total_items=paged.total_items,
            total_pages=paged.total_pages,
        )

    def list_linked_users(
        self,
        principal: Principal,
        property_id: str,
        page: int,
        page_size: int,
    ) -> LinkedUserListResult:
        """Colaboradores com vinculo oficial vigente na propriedade (`listPropertyLinkedUsers`).

        A fonte e `listPropertyUserLinks`, do Servico de Usuarios (ADR-016), que define o
        criterio de colaborador, a ordem e a paginacao. O setor de cada item vem do cadastro
        de setores deste servico. `email` so sai para quem tem `users.personalData.read`
        sem escopo; sem ela, o campo nao existe no item. Sem resposta do Servico de
        Usuarios, a consulta e impedida (HTTP 503).

        O item nao tem `cpf`: por decisao de Eduardo Kipper de 2026-11-05, o campo sai do
        `LinkedUser`, porque o `UserLink` de `listPropertyUserLinks` nao traz o CPF.
        """

        self._require_property(principal, property_id)
        self._get_existing(property_id)

        if self._user_links is None or self._sector_catalog is None:
            raise DependencyUnavailableError

        try:
            links = self._user_links.list_links(property_id, page, page_size)
        except PropertyUserLinksUnavailableError as exc:
            # A recusa do Servico de Usuarios volta como 403, e nao 503 (D6).
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        sectors = self._sector_catalog.find_by_ids([link.sector_id for link in links.items])
        with_personal_data = principal.has_unrestricted(USERS_PERSONAL_DATA_READ)

        return LinkedUserListResult(
            items=tuple(
                _linked_user(link, sectors, with_personal_data) for link in links.items
            ),
            page=links.page,
            page_size=links.page_size,
            total_items=links.total_items,
            total_pages=links.total_pages,
        )

    def list_selectable(self, principal: Principal) -> tuple[Property, ...]:
        """Propriedades disponiveis para novos vinculos; a inativa fica de fora.

        Com escopo, so a propriedade do vinculo (SPEC-020).
        """

        reach = resolve_property_reach(principal, PROPERTIES_READ, self._official_links)

        return tuple(
            prop
            for prop in self._repository.list_selectable()
            if reach.covers(prop.property_id)
        )

    def _require_property(self, principal: Principal, property_id: str) -> None:
        """`structures.properties.read` com o alcance da propriedade (ADR-007, SPEC-020)."""

        reach = resolve_property_reach(principal, PROPERTIES_READ, self._official_links)
        if not reach.covers(property_id):
            raise PermissionDeniedError(PROPERTIES_READ)

    def _ensure_manager_candidate(
        self, manager_id: str | None, property_id: str | None = None
    ) -> Sequence[PropertyManager] | None:
        """Confere o responsavel em `listPropertyManagerCandidates` (TASK-ORG-023).

        E candidato o usuario `active` com `structures.properties.manage`, como o
        Servico de Usuarios calcula. A operacao nao busca por identificador: o `org-api`
        pede a lista sem `query` e com o `limit` maximo e procura o `managerId` nela. Sem
        resposta do Servico de Usuarios, a escrita e impedida (HTTP 503, fail closed); com
        a lista cheia e sem o `managerId`, o resultado nao e conclusivo e a escrita tambem
        e impedida (PENDENTE no contrato de Usuarios: busca por identificador).

        Devolve a lista consultada, que a resposta reaproveita para o `managerName`.

        `property_id` vai na edicao e na reativacao, e nao no cadastro: quem tem
        `structures.properties.manage` so com escopo so e candidato na propriedade do
        proprio vinculo, e numa propriedade nova o responsavel precisa ter a permissao sem
        escopo (SPEC-020, D7; DEC-016, q4).
        """

        if manager_id is None or self._manager_directory is None:
            return None

        try:
            candidates = self._manager_directory.search(
                None, MANAGER_CANDIDATES_LIMIT, property_id
            )
        except PropertyManagerDirectoryUnavailableError as exc:
            raise DependencyUnavailableError from exc

        if any(candidate.id == manager_id for candidate in candidates):
            return candidates

        if len(candidates) >= MANAGER_CANDIDATES_LIMIT:
            raise DependencyUnavailableError

        raise PropertyManagerNotEligibleError

    def _get_for_write(self, property_id: str, expected_version: int | None) -> Property:
        """Exige o `If-Match` (428), a propriedade (404) e a versao lida igual a atual (412)."""

        if expected_version is None:
            raise PreconditionRequiredError

        prop = self._get_existing(property_id)
        if prop.version != expected_version:
            raise PreconditionFailedError

        return prop

    def _get_existing(self, property_id: str) -> Property:
        prop = self._repository.get_by_id(property_id)

        if prop is None:
            raise PropertyNotFoundError

        return prop

    def _view(
        self, prop: Property, candidates: Sequence[PropertyManager] | None = None
    ) -> PropertyView:
        """Propriedade com os dados de fora do cadastro; `candidates` e a lista de
        responsaveis ja consultada na mesma requisicao, quando houver."""

        counts = self._count_collaborators_or_none([prop.property_id])

        return PropertyView(
            property=prop,
            collaborators_count=counts.get(prop.property_id),
            job_titles_count=self._count_job_titles_or_none([prop.property_id]).get(
                prop.property_id
            ),
            photo_url=self._resolve_photo_urls([prop]).get(prop.property_id),
            sectors=self._type_sector_refs(prop),
            manager_name=self._manager_name_or_none(
                prop.data.manager_id, candidates, prop.property_id
            ),
        )

    def _manager_name_or_none(
        self,
        manager_id: str | None,
        candidates: Sequence[PropertyManager] | None = None,
        property_id: str | None = None,
    ) -> str | None:
        """`managerName`: o nome do responsavel em `listPropertyManagerCandidates`.

        O contrato de Usuarios nao tem consulta de usuario por identificador para este
        servico, entao o nome vem da mesma lista da conferencia do responsavel
        (`_ensure_manager_candidate`): sem `query`, com o `limit` maximo, procurando o
        `managerId`, reaproveitando a lista quando a escrita ja a consultou. O nome fica ausente quando o responsavel nao esta na lista (fora dos
        primeiros candidatos ou sem ser mais candidato) e quando o Servico de Usuarios
        nao responde; a propriedade continua sendo devolvida (PENDENTE no contrato de
        Usuarios: busca por identificador, TASK-ORG-056).
        """

        if manager_id is None or self._manager_directory is None:
            return None

        if candidates is None:
            try:
                candidates = self._manager_directory.search(
                    None, MANAGER_CANDIDATES_LIMIT, property_id
                )
            except PropertyManagerDirectoryUnavailableError:
                return None

        return next((c.name for c in candidates if c.id == manager_id), None)

    def _type_sector_refs(self, prop: Property) -> tuple[SectorRef, ...] | None:
        """Setores do tipo da propriedade, com nome (ADR-017).

        Mesma lista de `getPropertyTypeSectors`, inclusive o setor vinculado que ficou
        inativo. None quando o servico foi montado sem os setores.
        """

        if self._type_sectors is None or self._sector_catalog is None:
            return None

        sector_ids = self._type_sectors.get(prop.data.type).sector_ids
        found = self._sector_catalog.find_by_ids(sector_ids) if sector_ids else {}

        return tuple(found[sector_id] for sector_id in sector_ids if sector_id in found)

    def _count_job_titles_or_none(self, property_ids: list[str]) -> dict[str, int]:
        """`jobTitlesCount`: cargos distintos de quem tem vinculo oficial, sem os inativos.

        Os cargos vem do Servico de Usuarios em uma unica consulta, e o catalogo de cargos
        diz quais estao ativos (TASK-ORG-010, ADR-020). Um identificador que nao esta no
        catalogo nao e cargo ativo e nao conta. Sem resposta do Servico de Usuarios, a
        propriedade sai sem `jobTitlesCount`, como no contrato de Estrutura Organizacional.
        """

        if not property_ids or self._job_titles_reader is None or self._job_titles is None:
            return {}

        try:
            by_property = self._job_titles_reader.job_title_ids_by_property(property_ids)
        except PropertyJobTitlesUnavailableError:
            return {}

        all_ids = tuple(sorted({job_title_id for ids in by_property.values() for job_title_id in ids}))
        catalog = self._job_titles.get_by_ids(all_ids)

        return {
            property_id: sum(
                1
                for job_title_id in set(by_property.get(property_id, ()))
                if job_title_id in catalog and catalog[job_title_id].is_active
            )
            for property_id in property_ids
        }

    def _count_collaborators_or_none(self, property_ids: list[str]) -> Mapping[str, int]:
        """Conta os colaboradores em uma unica consulta; sem resposta, nao ha contagem.

        A propriedade continua sendo exibida sem `collaboratorsCount` quando o Servico
        de Usuarios nao responde (FEAT-ORG-001 e ADR-016).
        """

        if not property_ids:
            return {}

        try:
            return self._collaborator_counter.count_active_collaborators(property_ids)
        except CollaboratorCountUnavailableError:
            return {}

    def _resolve_photo_urls(self, props: Sequence[Property]) -> dict[str, str]:
        """Resolve a `photoUrl` de cada propriedade com `photoFileId` (ADR-015).

        A URL vale 15 minutos e nao e guardada entre requisicoes: cada leitura pede uma
        nova. Sem resposta do Servico de Arquivos, a propriedade sai sem `photoUrl`, e
        as demais fotos da mesma resposta nao sao pedidas, para que a indisponibilidade
        degrade a resposta sem somar um timeout por propriedade.
        """

        urls_by_file: dict[str, str | None] = {}
        urls: dict[str, str] = {}

        for prop in props:
            file_id = prop.data.photo_file_id
            if not file_id:
                continue

            if file_id not in urls_by_file:
                try:
                    urls_by_file[file_id] = self._photo_url_resolver.resolve_read_url(file_id)
                except PhotoUrlUnavailableError:
                    break

            url = urls_by_file[file_id]
            if url is not None:
                urls[prop.property_id] = url

        return urls

    def _sync_photo_links(
        self,
        previous_file_id: str | None,
        prop: Property,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        """Vincula a foto nova e desfaz o vinculo da anterior no Servico de Arquivos.

        Sem mudanca de `photoFileId`, o Servico de Arquivos nao e chamado. O vinculo da
        nova vem antes do desvinculo da anterior (TASK-ORG-022, ADR-015). A propriedade
        ja esta salva: uma falha nao desfaz a gravacao nem muda a resposta, e fica no
        log estruturado do cliente e num evento de auditoria com resultado `failure`,
        por decisao de Eduardo Kipper em 2026-10-22.
        """

        current_file_id = prop.data.photo_file_id
        if previous_file_id == current_file_id:
            return

        if current_file_id:
            try:
                self._photo_file_links.link(current_file_id, prop.property_id)
            except PhotoFileLinkError as exc:
                self._audit_photo_link_failure(
                    AuditAction.PROPERTY_PHOTO_LINK_FAILED,
                    prop,
                    current_file_id,
                    exc.reason,
                    principal,
                    correlation_id,
                )

        if previous_file_id:
            try:
                self._photo_file_links.unlink(previous_file_id, prop.property_id)
            except PhotoFileLinkError as exc:
                self._audit_photo_link_failure(
                    AuditAction.PROPERTY_PHOTO_UNLINK_FAILED,
                    prop,
                    previous_file_id,
                    exc.reason,
                    principal,
                    correlation_id,
                )

    def _audit_photo_link_failure(
        self,
        action: AuditAction,
        prop: Property,
        file_id: str,
        reason: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        event = replace(
            self._audit_event(action, prop, principal, correlation_id),
            success=False,
            metadata={"fileId": file_id, "reason": reason},
        )
        self._audit_trail.record(event)

    def _audit(
        self,
        action: AuditAction,
        prop: Property,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            self._audit_event(action, prop, principal, correlation_id, metadata)
        )

    def _audit_event(
        self,
        action: AuditAction,
        prop: Property,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        return AuditEvent(
            event_id=self._audit_event_id_factory(),
            action=action,
            resource_type=PROPERTY_RESOURCE_TYPE,
            resource_id=prop.property_id,
            user_id=principal.user_id,
            correlation_id=correlation_id,
            metadata=metadata or {},
            created_at=self._clock(),
        )


def _linked_user(
    link: PropertyUserLink,
    sectors: Mapping[str, SectorRef],
    with_personal_data: bool,
) -> LinkedUserView:
    """Monta o `LinkedUser`; um setor que este servico nao conhece e inconsistencia entre
    os servicos, e a consulta e impedida (HTTP 503) em vez de devolver um setor sem nome."""

    sector = sectors.get(link.sector_id)
    if sector is None:
        raise DependencyUnavailableError

    return LinkedUserView(
        user_id=link.user_id,
        sector=sector,
        name=link.name,
        email=link.email if with_personal_data else None,
    )


def _ended_manager_metadata(before: Property, after: Property) -> dict[str, Any]:
    """Historico do responsavel encerrado pela inativacao (`RN-ORG-21` e `RN-ORG-23`).

    Registra usuario, escopo, propriedade, data de encerramento e origem no evento
    `PropertyInactivated`; vazio quando a propriedade nao tinha responsavel.
    """

    if before.data.manager_id is None:
        return {}

    return {
        "endedResponsibility": {
            "userId": before.data.manager_id,
            "scope": "property",
            "propertyId": before.property_id,
            "endedAt": after.updated_at.isoformat(),
            "origin": "inactivateProperty",
        }
    }


def _ensure_status_change_allowed(current: PropertyStatus, requested: PropertyStatus) -> None:
    """Aceita manter a situacao ou alternar entre ativa e em implantacao."""

    if current is requested:
        return

    if PropertyStatus.INACTIVE in (current, requested):
        raise InvalidStatusChangeError


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
