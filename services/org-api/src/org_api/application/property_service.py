"""Casos de uso de cadastro e manutencao de propriedades (FEAT-ORG-001)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    InvalidStatusChangeError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyAlreadyExistsError,
    PropertyHasLinkedUsersError,
    PropertyNotFoundError,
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
from org_api.application.ports.property_repository import (
    PropertyQuery,
    PropertyRepository,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.brazilian_states import states_of_region
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    Principal,
)
from org_api.domain.property import (
    Property,
    PropertyAlreadyInactiveError,
    PropertyData,
    PropertyStatus,
    PropertyType,
    PropertyUpdate,
    format_property_code,
)
from org_api.domain.search_text import document_digits, normalize_search_text

PROPERTY_RESOURCE_TYPE = "property"


@dataclass(frozen=True, slots=True)
class PropertyView:
    """Propriedade com os dados que vem de fora do cadastro.

    `collaborators_count` e `job_titles_count` sao None quando o Servico de Usuarios nao
    responde, e `photo_url` e None sem foto ou quando o Servico de Arquivos nao a resolve.
    """

    property: Property
    collaborators_count: int | None
    job_titles_count: int | None = None
    photo_url: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyListResult:
    """Pagina de propriedades no formato de `Pagination` do contrato."""

    items: tuple[PropertyView, ...]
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

        return self._view(prop)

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
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        data = changes.apply_to(current.data)
        _ensure_status_change_allowed(current.status, data.status)

        owner = self._repository.get_by_document(data.document)
        if owner is not None and owner.property_id != current.property_id:
            raise PropertyAlreadyExistsError

        updated = current.with_data(data, updated_at=self._clock())
        self._repository.save(updated)
        self._audit(AuditAction.PROPERTY_UPDATED, updated, principal, correlation_id)
        self._sync_photo_links(current.data.photo_file_id, updated, principal, correlation_id)

        return self._view(updated)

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
            raise DependencyUnavailableError from exc

        linked_users = counts[property_id]

        if linked_users > 0:
            raise PropertyHasLinkedUsersError(linked_users)

        inactive = current.inactivate(updated_at=self._clock())
        self._repository.save(inactive)
        self._audit(AuditAction.PROPERTY_INACTIVATED, inactive, principal, correlation_id)

        return PropertyView(
            property=inactive,
            collaborators_count=0,
            job_titles_count=self._count_job_titles_or_none([inactive.property_id]).get(
                inactive.property_id
            ),
            photo_url=self._resolve_photo_urls([inactive]).get(inactive.property_id),
        )

    def get(self, principal: Principal, property_id: str) -> PropertyView:
        """Consulta uma propriedade, inclusive inativa."""

        _require(principal, PROPERTIES_READ)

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

        _require(principal, PROPERTIES_READ)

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

    def list_selectable(self, principal: Principal) -> tuple[Property, ...]:
        """Propriedades disponiveis para novos vinculos; a inativa fica de fora."""

        _require(principal, PROPERTIES_READ)

        return self._repository.list_selectable()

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

    def _view(self, prop: Property) -> PropertyView:
        counts = self._count_collaborators_or_none([prop.property_id])

        return PropertyView(
            property=prop,
            collaborators_count=counts.get(prop.property_id),
            job_titles_count=self._count_job_titles_or_none([prop.property_id]).get(
                prop.property_id
            ),
            photo_url=self._resolve_photo_urls([prop]).get(prop.property_id),
        )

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
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(self._audit_event(action, prop, principal, correlation_id))

    def _audit_event(
        self,
        action: AuditAction,
        prop: Property,
        principal: Principal,
        correlation_id: str | None,
    ) -> AuditEvent:
        return AuditEvent(
            event_id=self._audit_event_id_factory(),
            action=action,
            resource_type=PROPERTY_RESOURCE_TYPE,
            resource_id=prop.property_id,
            user_id=principal.user_id,
            correlation_id=correlation_id,
            created_at=self._clock(),
        )


def _ensure_status_change_allowed(current: PropertyStatus, requested: PropertyStatus) -> None:
    """Aceita manter a situacao ou alternar entre ativa e em implantacao."""

    if current is requested:
        return

    if PropertyStatus.INACTIVE in (current, requested):
        raise InvalidStatusChangeError


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
