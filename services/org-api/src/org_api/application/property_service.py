"""Casos de uso de cadastro e manutencao de propriedades (FEAT-ORG-001)."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.aggregates import read_aggregate
from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyAlreadyExistsError,
    PropertyHasLinkedUsersError,
    PropertyNotFoundError,
    SectorNotFoundError,
    raise_forbidden_from,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.invitation_cancellation import (
    INACTIVATE_PROPERTY,
    InvitationCancellations,
)
from org_api.application.official_link_names import (
    OfficialLinkNameResolver,
    OfficialLinkNames,
)
from org_api.application.pagination import Slice, paginate
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.collaborator_aggregates import (
    CollaboratorAggregates,
    UserPreview,
)
from org_api.application.ports.collaborator_counter import (
    CollaboratorCounter,
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.invitation_canceller import CancellationTarget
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
from org_api.application.ports.property_repository import (
    PropertyQuery,
    PropertyRepository,
)
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
    PropertySectorManagerRepository,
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
from org_api.application.ports.sector_link_counter import (
    SectorLinkCounter,
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.user_lookup import (
    UserLookup,
    UserLookupItem,
    UserLookupUnavailableError,
)
from org_api.application.scope_checks import resolve_property_reach
from org_api.application.sector_manager_endings import record_ended_sector_managers
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.brazilian_states import states_of_region
from org_api.domain.history import (
    HistoryContext,
    HistoryEntry,
    HistoryOrigin,
    ManagerRole,
    ended_sector_managers_entries,
    property_entries,
)
from org_api.domain.job_title import JobTitle
from org_api.domain.operation_impact import OperationImpact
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
    PropertyType,
    PropertyUpdate,
    format_property_code,
)
from org_api.domain.property_managers import (
    PropertyManagerAssignment,
    PropertyManagersInvalidError,
    item_field,
    new_manager_positions,
    resolve_managers,
    same_managers,
)
from org_api.domain.property_sector_managers import (
    ENDED_PROPERTY_INACTIVATED,
    link_status,
)
from org_api.domain.search_text import document_digits, normalize_search_text
from org_api.domain.status_filter import StatusFilter

PROPERTY_RESOURCE_TYPE = "property"
# Origem do evento `PropertyManagersChanged` (research D8).
MANAGERS_ORIGIN_UPDATE = "update"
MANAGERS_ORIGIN_ACTIVATE = "activate"


@dataclass(frozen=True, slots=True)
class PropertyView:
    """Propriedade com os dados que vem de fora do cadastro.

    `collaborators_count` e `job_titles_count` sao None quando o Servico de Usuarios nao
    responde, e `photo_url` e None sem foto ou quando o Servico de Arquivos nao a resolve.
    `sectors` e None na listagem, que pode omiti-los (schema `Property`).
    `manager_names` traz o nome de cada responsavel encontrado em `lookupUsersByIds`; um
    responsavel sem nome sai sem `name`, sem impedir a resposta (SPEC-013, research D4).
    `manager_links` traz o nome do cargo e da propriedade do vinculo oficial de cada
    responsavel, quando resolvidos (SPEC-013, research D10).
    `cancelled_invitations_count` so e preenchido pela inativacao (SPEC-010, D19).
    """

    property: Property
    collaborators_count: int | None
    job_titles_count: int | None = None
    photo_url: str | None = None
    sectors: tuple[SectorRef, ...] | None = None
    manager_names: Mapping[str, str] = field(default_factory=dict)
    # `linkStatus` de cada setor, so em `getProperty`; vazio sem a contagem (SPEC-009, D6).
    sector_link_status: Mapping[str, str] = field(default_factory=dict)
    manager_links: Mapping[str, OfficialLinkNames] = field(default_factory=dict)
    # Ate tres colaboradores para os avatares, so na listagem (SPEC-011, D5).
    collaborator_previews: tuple[UserPreview, ...] = ()
    cancelled_invitations_count: int = 0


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
    """Colaborador vinculado (`LinkedUser`); `email` e None sem `users.personalData.read`,
    e `job_title` e None quando o cargo do vinculo nao e encontrado (SPEC-009, D5)."""

    user_id: str
    sector: SectorRef
    name: str | None = None
    email: str | None = None
    job_title: JobTitle | None = None


@dataclass(frozen=True, slots=True)
class LinkedUserListResult:
    """Pagina de colaboradores vinculados, com a paginacao do Servico de Usuarios.

    `pending_invitations_count` so vem na primeira pagina, sem setor e sem busca; None
    quando nao foi pedida ou nao pode ser lida (SPEC-018, research D5).
    """

    items: tuple[LinkedUserView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int
    pending_invitations_count: int | None = None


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
        cancellations: InvitationCancellations,
        history_recorder: HistoryRecorder,
        job_titles_reader: PropertyJobTitlesReader | None = None,
        job_titles: JobTitleRepository | None = None,
        user_lookup: UserLookup | None = None,
        type_sectors: PropertyTypeSectorRepository | None = None,
        sector_catalog: SectorCatalog | None = None,
        user_links: PropertyUserLinks | None = None,
        official_links: OfficialLinkReader | None = None,
        sector_link_counter: SectorLinkCounter | None = None,
        sector_managers: PropertySectorManagerRepository | None = None,
        aggregates: CollaboratorAggregates | None = None,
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
        self._cancellations = cancellations
        self._history_recorder = history_recorder
        self._job_titles_reader = job_titles_reader
        self._job_titles = job_titles
        self._user_lookup = user_lookup
        self._type_sectors = type_sectors
        self._sector_catalog = sector_catalog
        self._user_links = user_links
        self._official_links = official_links
        self._sector_link_counter = sector_link_counter
        self._sector_managers = sector_managers
        self._aggregates = aggregates
        self._link_names = OfficialLinkNameResolver(repository, job_titles)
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

        A propriedade nasce `active`: a entrada nao aceita situacao (ADR-037).
        """

        _require(principal, PROPERTIES_CREATE)

        if self._repository.get_by_document(data.document) is not None:
            raise PropertyAlreadyExistsError

        now = self._clock()
        managers = resolve_managers(data.managers, (), now)
        # No cadastro, a conferencia vai sem `propertyId` (SPEC-020).
        known_users = self._ensure_manager_candidates(data.managers, ())

        prop = Property(
            property_id=self._property_id_factory(),
            code=format_property_code(self._code_sequence.next_value()),
            data=replace(data, managers=managers),
            created_at=now,
            updated_at=now,
        )
        history = self._history_recorder.prepare(
            property_entries, actor_id=principal.user_id or "", occurred_at=now
        )
        self._repository.save(prop, history)
        self._audit(AuditAction.PROPERTY_CREATED, prop, principal, correlation_id)
        self._sync_photo_links(None, prop, principal, correlation_id)

        return self._view(prop, known_users)

    def update(
        self,
        principal: Principal,
        property_id: str,
        changes: PropertyUpdate,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Substitui os dados editaveis de uma propriedade, preservando o tipo e a situacao,
        que so muda por inativar e reativar (ADR-037).

        `expected_version` e a versao do `If-Match`; None quando o header nao veio
        (HTTP 428). Se ela nao e a versao atual, a edicao e recusada (HTTP 412, ADR-017).

        `managers` e a lista final de responsaveis, de 1 a 5 com um principal (SPEC-013,
        ADR-040; research D3). Ausente ou vazia, e recusada na propriedade que nao esta
        inativa (`RN-ORG-39`); na inativa, que fica sem responsaveis (`RN-ORG-21`), a lista
        com itens e recusada, e os responsaveis sao definidos na reativacao (decisoes de
        Eduardo Kipper de 2026-11-05 e 2026-11-06). So os responsaveis novos sao
        conferidos no Servico de Usuarios. A troca da lista incrementa a versao, como toda
        edicao, e gera o evento `PropertyManagersChanged` (research D8).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        data = changes.apply_to(current.data)
        now = self._clock()
        if current.is_inactive:
            if data.managers:
                raise PropertyManagersInvalidError
            managers: tuple[PropertyManagerAssignment, ...] = ()
        else:
            managers = resolve_managers(data.managers, current.data.managers, now)

        owner = self._repository.get_by_document(data.document)
        if owner is not None and owner.property_id != current.property_id:
            raise PropertyAlreadyExistsError

        known_users = self._ensure_manager_candidates(
            data.managers, current.data.managers, property_id
        )

        updated = current.with_data(replace(data, managers=managers), updated_at=now)
        history = self._history_recorder.prepare(
            property_entries,
            actor_id=principal.user_id or "",
            occurred_at=now,
            user_ids=_user_ids(current.data.managers, managers),
            known_names=_known_names(known_users),
        )
        self._repository.save(updated, history)
        self._audit(AuditAction.PROPERTY_UPDATED, updated, principal, correlation_id)
        self._audit_managers_change(
            current, updated, MANAGERS_ORIGIN_UPDATE, principal, correlation_id
        )
        self._sync_photo_links(current.data.photo_file_id, updated, principal, correlation_id)

        return self._view(updated, known_users)

    def inactivate(
        self,
        principal: Principal,
        property_id: str,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Inativa a propriedade sem usuarios de vinculo ativo (`RN-ORG-13`).

        Sem resposta do Servico de Usuarios, a inativacao e impedida (fail closed).
        Os convites pendentes nao bloqueiam e vem em `details.effects` da recusa (ADR-052);
        sem impedimento, sao cancelados antes da confirmacao (SPEC-010, D1). Exige o
        `If-Match` (HTTP 428) com a versao atual (HTTP 412, ADR-017).

        Na mesma transacao, os responsaveis dos setores da propriedade sao encerrados, com
        o evento `PropertySectorManagersEnded` e o motivo `propertyInactivated`; a
        reativacao nao os devolve (`RN-ORG-21`; SPEC-009, research D7).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        if current.is_inactive:
            raise PropertyAlreadyInactiveError

        now = self._clock()
        inactive = current.inactivate(updated_at=now)
        cancellation = self._cancellations.start(
            INACTIVATE_PROPERTY, property_id, principal, correlation_id
        )
        # As listas do setor sao lidas antes so para os nomes; valem as encerradas na
        # transacao, e quem so aparece nela fica sem nome (SPEC-012, D3).
        sector_lists = (
            self._sector_managers.lists_of_property(property_id)
            if self._sector_managers is not None
            else ()
        )
        history = self._history_recorder.prepare(
            _inactivation_entries,
            actor_id=principal.user_id or "",
            occurred_at=now,
            user_ids=_user_ids(current.data.managers, *(item.managers for item in sector_lists)),
        )

        def before_commit() -> None:
            impact = self.assess_inactivation(property_id)
            if impact.blocked:
                raise PropertyHasLinkedUsersError(impact.details)
            cancellation.cancel((CancellationTarget(property_ids=(property_id,)),))

        with cancellation.guard():
            ended_sector_managers = self._repository.inactivate(
                inactive, history, before_commit=before_commit
            )
        self._audit(
            AuditAction.PROPERTY_INACTIVATED,
            inactive,
            principal,
            correlation_id,
            metadata=_ended_manager_metadata(current, inactive) | cancellation.audit_metadata(),
        )
        record_ended_sector_managers(
            self._audit_trail,
            ended_sector_managers,
            ENDED_PROPERTY_INACTIVATED,
            principal.user_id,
            correlation_id,
            self._audit_event_id_factory,
            self._clock,
        )

        return PropertyView(
            property=inactive,
            collaborators_count=0,
            job_titles_count=self._count_job_titles_or_none([inactive.property_id]).get(
                inactive.property_id
            ),
            photo_url=self._resolve_photo_urls([inactive]).get(inactive.property_id),
            sectors=self._type_sector_refs(inactive),
            cancelled_invitations_count=cancellation.cancelled_count,
        )

    def preview_inactivation(self, principal: Principal, property_id: str) -> OperationImpact:
        """Consulta previa de `inactivate` (`getPropertyInactivationImpact`, SPEC-010, D6).

        So leitura, sem trava e sem `If-Match`: a mesma permissao, as mesmas recusas do
        registro e a mesma avaliacao da inativacao, sem cancelar convites nem auditar.
        """

        _require(principal, PROPERTIES_UPDATE)

        if self._get_existing(property_id).is_inactive:
            raise PropertyAlreadyInactiveError

        return self.assess_inactivation(property_id)

    def assess_inactivation(self, property_id: str) -> OperationImpact:
        """O que impede a inativacao e o que ela cancelaria (SPEC-010, D6; ADR-052).

        Usada pela recusa e pela consulta previa, que conferem antes a permissao, o registro
        e a situacao dele. Le a contagem na hora, sem cache, porque ela decide uma escrita
        (`RN-ORG-13`). Sem resposta do Servico de Usuarios, lanca DependencyUnavailableError.
        """

        try:
            links = self._collaborator_counter.count_property_links([property_id])[property_id]
        except CollaboratorCountUnavailableError as exc:
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        return OperationImpact.assess(
            code=PropertyHasLinkedUsersError.code,
            blocked=links.collaborators_count > 0,
            blocking={"linkedUsersCount": links.collaborators_count},
            effects={"pendingInvitationsCount": links.pending_invitations_count},
        )

    def activate(
        self,
        principal: Principal,
        property_id: str,
        managers: Sequence[PropertyManagerAssignment],
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyView:
        """Reativa a propriedade inativa como `active`, com os responsaveis informados
        (`activateProperty`, TASK-ORG-023; SPEC-013, ADR-040).

        Os responsaveis seguem as regras e as recusas do cadastro, e todos sao conferidos
        no Servico de Usuarios, com o `propertyId` (SPEC-020). Os anteriores nao voltam
        (`RN-ORG-40`).

        Exige `structures.properties.update` e o `If-Match` com a versao atual (ADR-017).
        A propriedade `active` e recusada com `PROPERTY_NOT_INACTIVE`. Vinculos, responsabilidades e convites encerrados na
        inativacao nao voltam (`RN-ORG-27` a `RN-ORG-29`).
        """

        _require(principal, PROPERTIES_UPDATE)

        current = self._get_for_write(property_id, expected_version)
        if not current.is_inactive:
            raise PropertyNotInactiveError

        now = self._clock()
        resolved = resolve_managers(managers, (), now)
        known_users = self._ensure_manager_candidates(managers, (), property_id)
        active = current.activate(resolved, updated_at=now)
        history = self._history_recorder.prepare(
            property_entries,
            actor_id=principal.user_id or "",
            occurred_at=now,
            user_ids=_user_ids(current.data.managers, resolved),
            known_names=_known_names(known_users),
        )
        self._repository.save(active, history)
        self._audit(AuditAction.PROPERTY_ACTIVATED, active, principal, correlation_id)
        self._audit_managers_change(
            current, active, MANAGERS_ORIGIN_ACTIVATE, principal, correlation_id
        )

        return self._view(active, known_users)

    def get(self, principal: Principal, property_id: str) -> PropertyView:
        """Consulta uma propriedade, inclusive inativa.

        Com `structures.properties.read` so com escopo, so a propriedade do vinculo: outro
        identificador, exista ou nao, responde 403, antes de ler o banco (SPEC-020, D3;
        DEC-016, q1).
        """

        self._require_property(principal, property_id)
        view = self._view(self._get_existing(property_id))

        return replace(view, sector_link_status=self._sector_link_status(view))

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: StatusFilter | None = None,
        search: str | None = None,
        property_type: PropertyType | None = None,
        region: str | None = None,
        sort_by: ListSortBy = ListSortBy.NAME,
        descending: bool = False,
    ) -> PropertyListResult:
        """Lista as propriedades, paginadas, ordenadas por nome e ascendentes por padrao.

        Sem `status`, as propriedades inativas nao aparecem; com `active` ou `inactive`, so
        essa situacao (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-169`); com `all`, todas, com o
        total calculado com a mesma condicao (DEC-012, SPEC-019). A busca procura o nome ou o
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
        previews = self._collaborator_previews(
            [property_id for property_id in property_ids if counts.get(property_id)]
        )
        # Os nomes dos responsaveis de toda a pagina numa so consulta (research D4), com o
        # cargo e a propriedade do vinculo (research D10).
        manager_names, manager_links = self._manager_people_or_empty(paged.items)

        return PropertyListResult(
            items=tuple(
                PropertyView(
                    property=prop,
                    collaborators_count=counts.get(prop.property_id),
                    job_titles_count=job_titles_counts.get(prop.property_id),
                    photo_url=photo_urls.get(prop.property_id),
                    manager_names=_names_of(prop, manager_names),
                    manager_links=_names_of(prop, manager_links),
                    collaborator_previews=previews.get(prop.property_id, ()),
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
        sector_id: str | None = None,
        search: str | None = None,
    ) -> LinkedUserListResult:
        """Colaboradores com vinculo oficial vigente na propriedade (`listPropertyLinkedUsers`).

        A fonte e `listPropertyUserLinks`, do Servico de Usuarios (ADR-016), que define o
        criterio de colaborador, a ordem e a paginacao. O setor de cada item vem do cadastro
        de setores deste servico. `email` so sai para quem tem `users.personalData.read`
        sem escopo; sem ela, o campo nao existe no item. Sem resposta do Servico de
        Usuarios, a consulta e impedida (HTTP 503).

        O item nao tem `cpf`: por decisao de Eduardo Kipper de 2026-11-05, o campo sai do
        `LinkedUser`, porque o `UserLink` de `listPropertyUserLinks` nao traz o CPF.

        `sector_id` restringe aos colaboradores do setor, que precisa ser do tipo da
        propriedade (404 `SECTOR_NOT_FOUND`), e `search` procura no nome; os dois sao
        repassados ao Servico de Usuarios. `jobTitle` vem do cargo do vinculo, na tabela
        de cargos deste servico, e e omitido quando o cargo nao e encontrado (SPEC-009, D5).

        Na primeira pagina, sem `sector_id` e sem `search`, traz tambem quantos convites
        pendentes a propriedade tem, lidos na hora em `countPropertyUserLinks`, sem cache,
        para a tela avisar que eles nao sao transferidos. Sem a contagem, o campo fica de
        fora, e a lista continua (SPEC-018, research D5; DEC-075 q2).
        """

        self._require_property(principal, property_id)
        prop = self._get_existing(property_id)

        if self._user_links is None or self._sector_catalog is None:
            raise DependencyUnavailableError
        if sector_id is not None:
            self._ensure_type_sector(prop, sector_id)

        try:
            links = self._user_links.list_links(
                property_id, page, page_size, sector_id=sector_id, search=search
            )
        except PropertyUserLinksUnavailableError as exc:
            # A recusa do Servico de Usuarios volta como 403, e nao 503 (D6).
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        sectors = self._sector_catalog.find_by_ids([link.sector_id for link in links.items])
        job_titles = (
            self._job_titles.get_by_ids(
                tuple(dict.fromkeys(link.job_title_id for link in links.items))
            )
            if self._job_titles is not None and links.items
            else {}
        )
        with_personal_data = principal.has_unrestricted(USERS_PERSONAL_DATA_READ)

        return LinkedUserListResult(
            items=tuple(
                _linked_user(link, sectors, job_titles, with_personal_data)
                for link in links.items
            ),
            page=links.page,
            page_size=links.page_size,
            total_items=links.total_items,
            total_pages=links.total_pages,
            pending_invitations_count=(
                self._pending_invitations_count(property_id)
                if page == 1 and sector_id is None and not search
                else None
            ),
        )

    def _pending_invitations_count(self, property_id: str) -> int | None:
        """Convites pendentes da propriedade, ou None sem resposta do Servico de Usuarios."""

        try:
            links = self._collaborator_counter.count_property_links([property_id])
        except CollaboratorCountUnavailableError:
            return None

        count = links.get(property_id)
        return None if count is None else count.pending_invitations_count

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

    def _ensure_type_sector(self, prop: Property, sector_id: str) -> None:
        """O setor existe e e do tipo da propriedade (ADR-017); senao, 404 `SECTOR_NOT_FOUND`."""

        if self._type_sectors is None:
            raise DependencyUnavailableError
        if sector_id not in self._type_sectors.get(prop.data.type).sector_ids:
            raise SectorNotFoundError

    def _sector_link_status(self, view: PropertyView) -> dict[str, str]:
        """`linkStatus` dos setores do tipo, numa chamada a `countSectorUserLinks`.

        Com colaborador ou convite pendente no par, `withCollaborators`; sem nenhum,
        `withoutCollaborators`. Sem resposta do Servico de Usuarios, o campo e omitido em
        todos os setores, e o aplicativo mostra todos (SPEC-009, research D6).
        """

        if not view.sectors or self._sector_link_counter is None:
            return {}

        property_id = view.property.property_id
        try:
            counts = self._sector_link_counter.count(
                [sector.sector_id for sector in view.sectors], [property_id]
            )
        except SectorLinkCountUnavailableError:
            return {}

        statuses: dict[str, str] = {}
        for sector in view.sectors:
            count = counts.get((sector.sector_id, property_id))
            status = (
                link_status(count.linked_users_count, count.pending_invitations_count)
                if count is not None
                else None
            )
            if status is not None:
                statuses[sector.sector_id] = status

        return statuses

    def _require_property(self, principal: Principal, property_id: str) -> None:
        """`structures.properties.read` com o alcance da propriedade (ADR-007, SPEC-020)."""

        reach = resolve_property_reach(principal, PROPERTIES_READ, self._official_links)
        if not reach.covers(property_id):
            raise PermissionDeniedError(PROPERTIES_READ)

    def _ensure_manager_candidates(
        self,
        requested: Sequence[PropertyManagerAssignment],
        current: Sequence[PropertyManagerAssignment],
        property_id: str | None = None,
    ) -> dict[str, UserLookupItem]:
        """Confere os responsaveis novos em `lookupUsersByIds`, numa so chamada (research D3).

        E candidato o usuario devolvido com `managerCandidate` verdadeiro: `active` com
        `structures.properties.manage`. Quem ja era responsavel e continua nao e conferido
        de novo. Quem nao volta na consulta ou nao e candidato e recusado no item
        (`managers[<posicao>].id`), sem o valor. Sem resposta do Servico de Usuarios, a
        escrita e impedida (HTTP 503, fail closed).

        `property_id` vai na edicao e na reativacao, e nao no cadastro: quem tem
        `structures.properties.manage` so com escopo so e candidato na propriedade do
        proprio vinculo, e isso vale para cada responsavel (SPEC-020; DEC-016, q4).

        Devolve os usuarios encontrados, que a resposta reaproveita (nome e vinculo).
        """

        positions = new_manager_positions(requested, current)
        if not positions or self._user_lookup is None:
            return {}

        try:
            found = self._user_lookup.lookup([user_id for _, user_id in positions], property_id)
        except UserLookupUnavailableError as exc:
            raise DependencyUnavailableError from exc

        for position, user_id in positions:
            item = found.get(user_id)
            if item is None or not item.manager_candidate:
                raise PropertyManagersInvalidError(item_field(position))

        return dict(found)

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
        self, prop: Property, known_users: Mapping[str, UserLookupItem] | None = None
    ) -> PropertyView:
        """Propriedade com os dados de fora do cadastro; `known_users` sao os responsaveis
        ja obtidos em `lookupUsersByIds` na mesma requisicao, quando houver."""

        counts = self._count_collaborators_or_none([prop.property_id])
        manager_names, manager_links = self._manager_people_or_empty([prop], known_users)

        return PropertyView(
            property=prop,
            collaborators_count=counts.get(prop.property_id),
            job_titles_count=self._count_job_titles_or_none([prop.property_id]).get(
                prop.property_id
            ),
            photo_url=self._resolve_photo_urls([prop]).get(prop.property_id),
            sectors=self._type_sector_refs(prop),
            manager_names=manager_names,
            manager_links=manager_links,
        )

    def _manager_people_or_empty(
        self,
        props: Sequence[Property],
        known_users: Mapping[str, UserLookupItem] | None = None,
    ) -> tuple[dict[str, str], dict[str, OfficialLinkNames]]:
        """Nome, cargo e propriedade do vinculo dos responsaveis.

        Os usuarios vem de `lookupUsersByIds`, numa chamada por requisicao; o cliente
        divide os identificadores em lotes de 100, e o usuario e devolvido em qualquer
        situacao. Sem resposta do Servico de Usuarios, os responsaveis saem sem `name`,
        `jobTitleName` e `linkPropertyName`, e a resposta segue (research D4; caso de borda
        da spec). Cargo e propriedade sao lidos em lote no proprio banco, sem chamada nova
        ao Servico de Usuarios (research D10).
        """

        users = dict(known_users or {})
        missing = [
            manager.user_id
            for prop in props
            for manager in prop.data.managers
            if manager.user_id not in users
        ]
        if missing and self._user_lookup is not None:
            try:
                users.update(self._user_lookup.lookup(list(dict.fromkeys(missing))))
            except UserLookupUnavailableError:
                pass

        names = {user_id: item.name for user_id, item in users.items() if item.name}
        links = self._link_names.resolve(
            {
                user_id: (item.property_id, item.job_title_id)
                for user_id, item in users.items()
                if item.property_id or item.job_title_id
            }
        )

        return names, links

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

    def _collaborator_previews(
        self, property_ids: list[str]
    ) -> Mapping[str, tuple[UserPreview, ...]]:
        """Uma consulta por pagina, em nome de quem faz a requisicao (FR-017).

        Sem `users.users.read`, fora do alcance ou sem resposta, os cards ficam sem avatar.
        """

        if not property_ids or self._aggregates is None:
            return {}

        previews = read_aggregate(lambda: self._aggregates.preview_properties(property_ids))

        return previews if isinstance(previews, Mapping) else {}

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

    def _audit_managers_change(
        self,
        before: Property,
        after: Property,
        origin: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        """Evento `PropertyManagersChanged` quando a lista muda (FR-009, research D8).

        Traz a origem, a lista anterior e a nova, so com identificadores e papel. A entrada
        `managersChanged` do historico da propriedade espera o mecanismo da SPEC-012 (T033).
        """

        if same_managers(before.data.managers, after.data.managers):
            return

        self._audit(
            AuditAction.PROPERTY_MANAGERS_CHANGED,
            after,
            principal,
            correlation_id,
            metadata=managers_change_metadata(before, after, origin),
        )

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
    job_titles: Mapping[str, JobTitle],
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
        job_title=job_titles.get(link.job_title_id),
    )


def _inactivation_entries(
    context: HistoryContext,
    previous: Property | None,
    inactive: Property,
    ended: Sequence[EndedSectorManagers],
) -> tuple[HistoryEntry, ...]:
    """Itens da inativacao: os da propriedade e o de cada setor encerrado nela (D5)."""

    return (
        *property_entries(context, previous, inactive),
        *ended_sector_managers_entries(context, ended, HistoryOrigin.PROPERTY_INACTIVATED),
    )


def _user_ids(*managers: Iterable[ManagerRole]) -> list[str]:
    return [manager.user_id for items in managers for manager in items]


def _known_names(users: Mapping[str, UserLookupItem]) -> dict[str, str | None]:
    """Nomes ja obtidos na conferencia dos responsaveis, para o historico nao consultar de
    novo (SPEC-012, D3)."""

    return {user_id: item.name for user_id, item in users.items()}


def _ended_manager_metadata(before: Property, after: Property) -> dict[str, Any]:
    """Responsaveis encerrados pela inativacao (`RN-ORG-21`, `RN-ORG-23` e `RN-ORG-40`).

    Registra, para cada responsavel, usuario, escopo, propriedade, data de encerramento e
    origem no evento `PropertyInactivated`; vazio quando a propriedade nao tinha
    responsaveis (SPEC-013).
    """

    if not before.data.managers:
        return {}

    return {
        "endedResponsibilities": [
            {
                "userId": manager.user_id,
                "primary": manager.primary,
                "scope": "property",
                "propertyId": before.property_id,
                "endedAt": after.updated_at.isoformat(),
                "origin": "inactivateProperty",
            }
            for manager in before.data.managers
        ]
    }


def managers_change_metadata(
    before: Property,
    after: Property,
    origin: str,
    operation_id: str | None = None,
) -> dict[str, Any]:
    """Metadados do evento `PropertyManagersChanged`: origem, lista anterior e nova
    (identificador e papel) e, nas operacoes internas, a chave da operacao (research D8)."""

    metadata: dict[str, Any] = {
        "origin": origin,
        "previousManagers": _managers_metadata(before.data.managers),
        "managers": _managers_metadata(after.data.managers),
    }
    if operation_id is not None:
        metadata["operationId"] = operation_id

    return metadata


def _managers_metadata(
    managers: Sequence[PropertyManagerAssignment],
) -> list[dict[str, Any]]:
    return [{"userId": manager.user_id, "primary": manager.primary} for manager in managers]


def _names_of[ValueT](prop: Property, names: Mapping[str, ValueT]) -> dict[str, ValueT]:
    return {
        manager.user_id: names[manager.user_id]
        for manager in prop.data.managers
        if manager.user_id in names
    }


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
