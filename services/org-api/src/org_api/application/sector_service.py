"""Casos de uso de cadastro, detalhe, edicao, listagem e inativacao de setores.

FEAT-ORG-003, TASK-ORG-009 e TASK-ORG-015. A edicao e a inativacao exigem a versao
lida (`If-Match`, ADR-017). A presenca e o `propertiesCount` sao derivados dos vinculos
de setores por tipo de propriedade, sem coluna propria (ADR-017).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorAlreadyExistsError,
    SectorHasLinkedUsersError,
    SectorNotFoundError,
    UnknownJobTitlesError,
)
from org_api.application.pagination import Slice, paginate
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.job_title_catalog import JobTitleCatalog
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_counter import PropertyCounter
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.sector_link_inspector import (
    SectorBlockingLinks,
    SectorLinkInspector,
)
from org_api.application.ports.sector_repository import SectorQuery, SectorRepository
from org_api.application.sector_job_title_service import resolve_listed_job_titles
from org_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from org_api.domain.csv_report import build_csv
from org_api.domain.job_title import JobTitle, JobTitleRef
from org_api.domain.permissions import (
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    Principal,
)
from org_api.domain.property import PropertyType
from org_api.domain.search_text import normalize_search_text
from org_api.domain.sector import Sector, SectorPresence, SectorStatus, SectorType
from org_api.domain.sector_name import normalize_sector_name

SECTOR_RESOURCE_TYPE = "sector"
SECTORS_REPORT_RESOURCE_ID = "sectors-report"
REPORT_BLOCK_SIZE = 500
REPORT_HEADER = ("Setor", "Tipo", "Presença", "Propriedades", "Colaboradores", "Status")
SECTOR_TYPE_LABELS = {
    SectorType.OPERATIONAL: "Operacional",
    SectorType.ADMINISTRATIVE: "Administrativo",
    SectorType.SUPPORT: "Suporte",
}
SECTOR_STATUS_LABELS = {SectorStatus.ACTIVE: "Ativo", SectorStatus.INACTIVE: "Inativo"}
SECTOR_PRESENCE_LABELS = {
    SectorPresence.HOTELS: "Hotéis",
    SectorPresence.HEADQUARTERS: "Sedes",
}

# Presenca correspondente a cada tipo de propriedade (`SectorPresence`, ADR-017).
_PRESENCE_OF = {
    PropertyType.HOTEL: SectorPresence.HOTELS,
    PropertyType.HEADQUARTERS: SectorPresence.HEADQUARTERS,
}
# Tipo de propriedade que cada presenca indica: o inverso de `_PRESENCE_OF`.
_PROPERTY_TYPE_OF = {presence: property_type for property_type, presence in _PRESENCE_OF.items()}


@dataclass(frozen=True, slots=True)
class SectorView:
    """Setor com os dados que vem de fora do proprio cadastro.

    A `presence` do setor e o `properties_count` vem dos vinculos de setores por tipo de
    propriedade (ADR-017, TASK-ORG-015). `collaborators_count` e None: a contagem por
    setor vem do Servico de Usuarios (ADR-016), ainda sem cliente. `job_titles` so e
    preenchido na resposta de cadastro, como diz o contrato. `listed_job_titles` traz os
    cargos completos da lista do setor e so e preenchido no detalhe (TASK-ORG-010).
    """

    sector: Sector
    properties_count: int = 0
    collaborators_count: int | None = None
    job_titles: tuple[JobTitleRef, ...] | None = None
    listed_job_titles: tuple[JobTitle, ...] | None = None


@dataclass(frozen=True, slots=True)
class SectorListResult:
    """Pagina de setores no formato de `Pagination` do contrato."""

    items: tuple[SectorView, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def _new_sector_id() -> str:
    return f"sector-{uuid4()}"


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SectorService:
    """Orquestra autorizacao, regras, persistencia e auditoria dos setores."""

    def __init__(
        self,
        repository: SectorRepository,
        job_title_catalog: JobTitleCatalog,
        audit_trail: AuditTrail,
        link_inspector: SectorLinkInspector,
        property_type_sectors: PropertyTypeSectorRepository,
        property_counter: PropertyCounter,
        sector_job_titles: SectorJobTitleRepository,
        job_titles: JobTitleRepository,
        sector_id_factory: Callable[[], str] = _new_sector_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._job_title_catalog = job_title_catalog
        self._audit_trail = audit_trail
        self._link_inspector = link_inspector
        self._property_type_sectors = property_type_sectors
        self._property_counter = property_counter
        self._sector_job_titles = sector_job_titles
        self._job_titles = job_titles
        self._sector_id_factory = sector_id_factory
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def create(
        self,
        principal: Principal,
        name: str,
        sector_type: SectorType,
        job_title_ids: tuple[str, ...],
        correlation_id: str | None = None,
    ) -> SectorView:
        """Cadastra um setor com nome inedito, ativo e sem presenca.

        Lanca UnknownJobTitlesError quando algum cargo nao existe no catalogo e
        SectorAlreadyExistsError quando o nome ja e usado, sem diferenciar maiusculas e
        acentos (`RN-ORG-67`). Gravar o vinculo dos cargos ao setor e a TASK-ORG-010.
        """

        _require(principal, SECTORS_CREATE)

        job_titles = self._resolve_job_titles(job_title_ids)

        if self._repository.get_by_normalized_name(normalize_sector_name(name)) is not None:
            raise SectorAlreadyExistsError

        sector = Sector.new(
            sector_id=self._sector_id_factory(),
            name=name,
            sector_type=sector_type,
            created_at=self._clock(),
        )
        self._repository.save(sector)
        self._audit(AuditAction.SECTOR_CREATED, sector, principal, correlation_id)

        return SectorView(sector=sector, job_titles=job_titles)

    def form_options(self, principal: Principal) -> tuple[SectorType, ...]:
        """Tipos de setor do formulario (`getSectorFormOptions`).

        Cargos nao fazem parte das opcoes: o catalogo de cargos tem rota propria (ADR-020).
        """

        _require(principal, SECTORS_READ)

        return tuple(SectorType)

    def get(self, principal: Principal, sector_id: str) -> SectorView:
        """Consulta um setor, ativo ou inativo (`getSector`), com os cargos vinculados.

        A TASK-ORG-010 pede os cargos no detalhe do setor. O contrato declara `jobTitles`
        no objeto `Sector` e deixa PENDENTE se ele integra as demais rotas, que por isso
        continuam sem o campo.
        """

        _require(principal, SECTORS_READ)

        view = self._view(self._get_existing(sector_id))

        return replace(view, listed_job_titles=self._listed_job_titles(sector_id))

    def update(
        self,
        principal: Principal,
        sector_id: str,
        name: str,
        sector_type: SectorType,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> SectorView:
        """Substitui o nome e o tipo do setor (`updateSector`).

        `expected_version` e a versao do `If-Match`; None quando o header nao veio.
        O nome continua unico entre os setores, sem diferenciar maiusculas e acentos.
        """

        _require(principal, SECTORS_UPDATE)
        current = self._get_for_write(sector_id, expected_version)

        same_name = self._repository.get_by_normalized_name(normalize_sector_name(name))
        if same_name is not None and same_name.sector_id != current.sector_id:
            raise SectorAlreadyExistsError

        updated = current.edited(name, sector_type, self._clock())
        self._repository.save(updated)
        self._audit(AuditAction.SECTOR_UPDATED, updated, principal, correlation_id)

        return self._view(updated)

    def inactivate(
        self,
        principal: Principal,
        sector_id: str,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> SectorView:
        """Inativa o setor (`inactivateSector`).

        Recusa a inativacao enquanto houver vinculos ativos (`RN-ORG-61` a
        `RN-ORG-64`). A conferencia roda dentro da gravacao, com o setor bloqueado
        contra o vinculo por tipo simultaneo (TASK-ORG-015). A inativacao nao altera os
        cargos do catalogo nem a lista de cargos do setor: a `RN-ORG-94`, que os inativava
        junto, foi descontinuada (TASK-ORG-015).
        """

        _require(principal, SECTORS_UPDATE)
        current = self._get_for_write(sector_id, expected_version)

        inactive = current.inactivated(self._clock())

        self._repository.save(inactive, check=lambda: self._ensure_unlinked(sector_id))
        self._audit(AuditAction.SECTOR_INACTIVATED, inactive, principal, correlation_id)

        return SectorView(sector=inactive)

    def _ensure_unlinked(self, sector_id: str) -> None:
        """Lanca o 409 `SECTOR_HAS_LINKED_USERS` quando ha vinculo ativo; unico ponto do erro."""

        links = self._link_inspector.find_blocking_links(sector_id)
        if links.any:
            raise SectorHasLinkedUsersError(_blocking_details(links))

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: SectorStatus | None = None,
        search: str | None = None,
        presence: SectorPresence | None = None,
        sector_type: SectorType | None = None,
        sort_by: ListSortBy = ListSortBy.NAME,
        descending: bool = False,
    ) -> SectorListResult:
        """Lista os setores paginados, ordenados por nome e ascendentes por padrao.

        Sem `status`, so os ativos aparecem; com `inactive`, so os inativos
        (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-170`). A busca procura o nome sem
        diferenciar caixa e acento. `presence` seleciona os setores vinculados ao tipo de
        propriedade correspondente (`hotels` e `headquarters`, ADR-017). Quando a pagina pedida passa da ultima e ha
        resultados, devolve a ultima pagina e o numero dela, como descreve o parametro
        `page` do contrato.
        """

        _require(principal, SECTORS_READ)

        search_text = normalize_search_text(search) if search else ""
        presence_ids = self._sector_ids_of(presence) if presence is not None else None

        def fetch(offset: int, limit: int) -> Slice[Sector]:
            result = self._repository.list_page(
                SectorQuery(
                    status=status,
                    search_text=search_text or None,
                    sector_type=sector_type,
                    sector_ids=presence_ids,
                    sort_by=sort_by,
                    descending=descending,
                    offset=offset,
                    limit=limit,
                )
            )

            return Slice(items=result.items, total_items=result.total_items)

        paged = paginate(fetch, page, page_size)

        # Uma leitura dos vinculos por pagina, e a contagem so quando algum setor da
        # pagina esta vinculado, em vez de uma consulta por setor.
        types_by_sector = self._types_by_sector() if paged.items else {}
        linked = any(sector.sector_id in types_by_sector for sector in paged.items)
        counts = self._property_counter.count_by_type() if linked else {}

        return SectorListResult(
            items=tuple(
                _derived_view(sector, types_by_sector.get(sector.sector_id, ()), counts)
                for sector in paged.items
            ),
            page=paged.page,
            page_size=paged.page_size,
            total_items=paged.total_items,
            total_pages=paged.total_pages,
        )

    def _view(self, sector: Sector) -> SectorView:
        """Setor com a presenca e o `propertiesCount` derivados dos vinculos (ADR-017).

        Conta as propriedades so quando o setor esta vinculado a algum tipo.
        """

        types = self._property_type_sectors.types_of_sector(sector.sector_id)
        counts = self._property_counter.count_by_type() if types else {}

        return _derived_view(sector, types, counts)

    def _types_by_sector(self) -> dict[str, tuple[PropertyType, ...]]:
        """Tipos de propriedade de cada setor vinculado, com uma leitura por tipo."""

        by_sector: dict[str, list[PropertyType]] = {}
        for property_type in PropertyType:
            for sector_id in self._property_type_sectors.get(property_type).sector_ids:
                by_sector.setdefault(sector_id, []).append(property_type)

        return {sector_id: tuple(types) for sector_id, types in by_sector.items()}

    def _listed_job_titles(self, sector_id: str) -> tuple[JobTitle, ...]:
        return resolve_listed_job_titles(
            self._job_titles, self._sector_job_titles.get(sector_id).job_title_ids
        )

    def export_report(
        self,
        principal: Principal,
        correlation_id: str | None = None,
        status: SectorStatus | None = None,
        search: str | None = None,
        presence: SectorPresence | None = None,
        sector_type: SectorType | None = None,
    ) -> bytes:
        """Gera o CSV localizado de todos os setores que casam com os filtros.

        Usa os mesmos filtros da listagem, mas sem paginacao: o relatorio traz todas as
        linhas, lidas em blocos. As colunas Propriedades e Colaboradores saem vazias
        enquanto o vinculo de setores a propriedade (TASK-ORG-002) e a contagem por
        setor do Servico de Usuarios (ADR-016) nao alimentam o relatorio. A exportacao
        gera evento de auditoria da categoria Seguranca (ADR-008) com os filtros e o
        numero de linhas, depois que o arquivo esta pronto.
        """

        _require(principal, SECTORS_READ)

        search_text = normalize_search_text(search) if search else ""
        presence_ids = self._sector_ids_of(presence) if presence is not None else None
        sectors: list[Sector] = []
        offset = 0

        while True:
            result = self._repository.list_page(
                SectorQuery(
                    status=status,
                    search_text=search_text or None,
                    sector_type=sector_type,
                    sector_ids=presence_ids,
                    sort_by=ListSortBy.NAME,
                    descending=False,
                    offset=offset,
                    limit=REPORT_BLOCK_SIZE,
                )
            )
            sectors.extend(result.items)
            offset += REPORT_BLOCK_SIZE
            if not result.items or offset >= result.total_items:
                break

        types_by_sector = self._types_by_sector()
        rows = [
            (
                sector.name,
                SECTOR_TYPE_LABELS[sector.type],
                ", ".join(
                    SECTOR_PRESENCE_LABELS[_PRESENCE_OF[item]]
                    for item in types_by_sector.get(sector.sector_id, ())
                ),
                "",
                "",
                SECTOR_STATUS_LABELS[sector.status],
            )
            for sector in sectors
        ]
        content = build_csv(REPORT_HEADER, rows)

        filters = {
            key: value
            for key, value in (
                ("status", status.value if status else None),
                ("search", search),
                ("presence", presence.value if presence else None),
                ("type", sector_type.value if sector_type else None),
            )
            if value is not None
        }
        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=AuditAction.SECTORS_REPORT_EXPORTED,
                resource_type=SECTOR_RESOURCE_TYPE,
                resource_id=SECTORS_REPORT_RESOURCE_ID,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                category=AuditCategory.SECURITY,
                metadata={"filters": filters, "rowCount": len(rows)},
                created_at=self._clock(),
            )
        )

        return content

    def _sector_ids_of(self, presence: SectorPresence) -> tuple[str, ...]:
        """Setores vinculados ao tipo de propriedade que a presenca indica."""

        return self._property_type_sectors.get(_PROPERTY_TYPE_OF[presence]).sector_ids

    def _get_existing(self, sector_id: str) -> Sector:
        sector = self._repository.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError

        return sector

    def _get_for_write(self, sector_id: str, expected_version: int | None) -> Sector:
        """Exige o `If-Match` (428), o setor (404) e a versao lida igual a atual (412)."""

        if expected_version is None:
            raise PreconditionRequiredError

        sector = self._get_existing(sector_id)
        if sector.version != expected_version:
            raise PreconditionFailedError

        return sector

    def _resolve_job_titles(self, job_title_ids: tuple[str, ...]) -> tuple[JobTitleRef, ...]:
        unique_ids = tuple(dict.fromkeys(job_title_ids))
        found = self._job_title_catalog.find_by_ids(unique_ids)

        if any(job_title_id not in found for job_title_id in unique_ids):
            raise UnknownJobTitlesError

        return tuple(found[job_title_id] for job_title_id in unique_ids)

    def _audit(
        self,
        action: AuditAction,
        sector: Sector,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(self._audit_event(action, sector, principal, correlation_id))

    def _audit_event(
        self,
        action: AuditAction,
        sector: Sector,
        principal: Principal,
        correlation_id: str | None,
    ) -> AuditEvent:
        return AuditEvent(
            event_id=self._audit_event_id_factory(),
            action=action,
            resource_type=SECTOR_RESOURCE_TYPE,
            resource_id=sector.sector_id,
            user_id=principal.user_id,
            correlation_id=correlation_id,
            created_at=self._clock(),
        )


def _derived_view(
    sector: Sector,
    types: tuple[PropertyType, ...],
    counts: dict[PropertyType, int],
) -> SectorView:
    """Setor com a presenca dos tipos vinculados e a soma das propriedades desses tipos.

    O setor esta em todas as propriedades dos tipos aos quais esta vinculado (ADR-017),
    entao o `propertiesCount` soma as propriedades nao inativas desses tipos.
    """

    if not types:
        return SectorView(sector=sector)

    return SectorView(
        sector=replace(sector, presence=tuple(_PRESENCE_OF[item] for item in types)),
        properties_count=sum(counts.get(item, 0) for item in types),
    )


def _blocking_details(links: SectorBlockingLinks) -> dict[str, object]:
    """Monta `details` do `SECTOR_HAS_LINKED_USERS` so com o que bloqueou."""

    details: dict[str, object] = {}
    if links.property_types:
        details["propertyTypes"] = list(links.property_types)
    if links.linked_users_count:
        details["linkedUsersCount"] = links.linked_users_count
    if links.pending_invitations_count:
        details["pendingInvitationsCount"] = links.pending_invitations_count
    if links.active_responsibilities_count:
        details["activeResponsibilitiesCount"] = links.active_responsibilities_count

    return details


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
