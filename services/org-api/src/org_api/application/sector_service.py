"""Casos de uso de cadastro, detalhe, edicao, listagem, inativacao, reativacao e ranking de setores.

FEAT-ORG-003, TASK-ORG-009, TASK-ORG-015, TASK-ORG-021, TASK-ORG-023 e TASK-ORG-026. O
cadastro nao recebe cargos: a lista de cargos do setor e mantida em
`sector_job_title_service`. A edicao, a inativacao e a reativacao exigem a versao lida
(`If-Match`, ADR-017). A presenca e o `propertiesCount` sao derivados dos vinculos de
setores por tipo de propriedade, sem coluna propria (ADR-017). O `collaboratorsCount` vem
de `countSectorUserLinks`, do Servico de Usuarios, e e None quando ele nao responde
(decisao de Eduardo Kipper em 2026-10-22, TASK-ORG-026).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorAlreadyExistsError,
    SectorHasLinkedUsersError,
    SectorNotFoundError,
    raise_forbidden_from,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.invitation_cancellation import (
    INACTIVATE_SECTOR,
    InvitationCancellations,
)
from org_api.application.pagination import Slice, paginate
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.invitation_canceller import CancellationTarget
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_counter import PropertyCounter
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_collaborator_counter import (
    SectorCollaboratorCounter,
    SectorCollaboratorCountUnavailableError,
)
from org_api.application.ports.sector_link_inspector import SectorLinkInspector
from org_api.application.ports.sector_repository import SectorQuery, SectorRepository
from org_api.application.ports.structure_link_counter import (
    StructureLinkCountUnavailableError,
)
from org_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from org_api.domain.csv_report import build_csv
from org_api.domain.history import (
    HistoryEntry,
    sector_entries,
    sector_inactivation_entries,
)
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.permissions import (
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    Principal,
)
from org_api.domain.property import PropertyType
from org_api.domain.search_text import normalize_search_text
from org_api.domain.sector import (
    SECTOR_TYPE_LABELS,
    Sector,
    SectorAlreadyInactiveError,
    SectorPresence,
    SectorStatus,
    SectorType,
    format_sector_code,
)
from org_api.domain.sector_name import normalize_sector_name
from org_api.domain.status_filter import StatusFilter, sector_statuses

SECTOR_RESOURCE_TYPE = "sector"
SECTORS_REPORT_RESOURCE_ID = "sectors-report"
REPORT_BLOCK_SIZE = 500
REPORT_HEADER = ("Setor", "Tipo", "Presença", "Propriedades", "Colaboradores", "Status")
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


class PresenceRankingMetric(str, Enum):
    """Metrica do ranking de presenca (`metric` de `getSectorPresenceRanking`)."""

    PROPERTIES = "properties"
    COLLABORATORS = "collaborators"


@dataclass(frozen=True, slots=True)
class SectorView:
    """Setor com os dados que vem de fora do proprio cadastro.

    A `presence` do setor e o `properties_count` vem dos vinculos de setores por tipo de
    propriedade (ADR-017, TASK-ORG-015). `collaborators_count` vem do Servico de Usuarios
    (ADR-016, TASK-ORG-026) e e None quando ele nao responde. `cancelled_invitations_count` so
    e preenchido pela inativacao (SPEC-010, D19).
    """

    sector: Sector
    properties_count: int = 0
    collaborators_count: int | None = None
    cancelled_invitations_count: int = 0


@dataclass(frozen=True, slots=True)
class PresenceRankingItem:
    """Setor ativo no ranking, com o valor da metrica; None quando a contagem falta."""

    sector: Sector
    value: int | None


@dataclass(frozen=True, slots=True)
class PresenceRankingResult:
    """Ranking de presenca: `max` e o maior valor da rede, None quando a contagem falta."""

    metric: PresenceRankingMetric
    items: tuple[PresenceRankingItem, ...]
    max: int | None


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
        audit_trail: AuditTrail,
        link_inspector: SectorLinkInspector,
        property_type_sectors: PropertyTypeSectorRepository,
        property_counter: PropertyCounter,
        code_sequence: CodeSequence,
        collaborator_counter: SectorCollaboratorCounter,
        cancellations: InvitationCancellations,
        history_recorder: HistoryRecorder,
        sector_id_factory: Callable[[], str] = _new_sector_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._audit_trail = audit_trail
        self._link_inspector = link_inspector
        self._cancellations = cancellations
        self._property_type_sectors = property_type_sectors
        self._property_counter = property_counter
        self._code_sequence = code_sequence
        self._collaborator_counter = collaborator_counter
        self._history_recorder = history_recorder
        self._sector_id_factory = sector_id_factory
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def create(
        self,
        principal: Principal,
        name: str,
        sector_type: SectorType,
        correlation_id: str | None = None,
    ) -> SectorView:
        """Cadastra um setor com nome inedito, ativo, sem presenca e sem cargos.

        Lanca SectorAlreadyExistsError quando o nome ja e usado, sem diferenciar
        maiusculas e acentos (`RN-ORG-67`). Os cargos entram depois, por
        `replaceSectorJobTitles` (TASK-ORG-021).
        """

        _require(principal, SECTORS_CREATE)

        if self._repository.get_by_normalized_name(normalize_sector_name(name)) is not None:
            raise SectorAlreadyExistsError

        sector = Sector.new(
            sector_id=self._sector_id_factory(),
            name=name,
            sector_type=sector_type,
            created_at=self._clock(),
            # O numero e consumido so depois das recusas, e um numero consumido nunca volta
            # (`RN-ORG-66`): se a gravacao falhar, ele fica sem uso.
            code=format_sector_code(self._code_sequence.next_value()),
        )
        self._repository.save(sector, self._history_of(principal, sector))
        self._audit(AuditAction.SECTOR_CREATED, sector, principal, correlation_id)

        # O setor acabou de ser cadastrado: ninguem tem vinculo com ele ainda.
        return SectorView(sector=sector, collaborators_count=0)

    def form_options(self, principal: Principal) -> tuple[SectorType, ...]:
        """Tipos de setor do formulario (`getSectorFormOptions`).

        Cargos nao fazem parte das opcoes: o catalogo de cargos tem rota propria (ADR-020).
        """

        _require(principal, SECTORS_READ)

        return tuple(SectorType)

    def get(self, principal: Principal, sector_id: str) -> SectorView:
        """Consulta um setor, ativo ou inativo (`getSector`).

        Sem `jobTitles`: o schema `Sector` do contrato nao tem o campo desde a TASK-DOC-043.
        Os cargos do setor sao consultados em `getSectorJobTitles` (TASK-ORG-010).
        """

        _require(principal, SECTORS_READ)

        return self._view(self._get_existing(sector_id))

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
        self._repository.save(updated, self._history_of(principal, updated))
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

        Recusa a inativacao enquanto o setor estiver vinculado a tipo de propriedade
        (`RN-ORG-61` e ADR-052). A conferencia roda dentro da gravacao, com o setor bloqueado
        contra o vinculo por tipo simultaneo (TASK-ORG-015), e, sem impedimento, os convites
        pendentes do setor sao cancelados antes da confirmacao (SPEC-010, D1). A lista de
        cargos do setor fica vazia, e os cargos continuam ativos e nas listas dos demais
        setores (SPEC-010, D8): a `RN-ORG-94`, que os inativava junto, foi descontinuada.
        """

        _require(principal, SECTORS_UPDATE)
        current = self._get_for_write(sector_id, expected_version)

        inactive = current.inactivated(self._clock())

        cancellation = self._cancellations.start(
            INACTIVATE_SECTOR, sector_id, principal, correlation_id
        )

        def before_commit() -> None:
            self._ensure_can_inactivate(sector_id)
            cancellation.cancel((CancellationTarget(sector_id=sector_id),))

        with cancellation.guard():
            removed_job_titles = self._repository.inactivate(
                inactive,
                self._history_of(principal, inactive, sector_inactivation_entries),
                before_commit,
            )
        self._audit(
            AuditAction.SECTOR_INACTIVATED,
            inactive,
            principal,
            correlation_id,
            metadata={"removedJobTitlesCount": removed_job_titles}
            | cancellation.audit_metadata(),
        )

        return SectorView(
            sector=inactive,
            collaborators_count=self._collaborators_or_none([sector_id]).get(sector_id),
            cancelled_invitations_count=cancellation.cancelled_count,
        )

    def activate(
        self,
        principal: Principal,
        sector_id: str,
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> SectorView:
        """Reativa o setor inativo (`activateSector`, TASK-ORG-023).

        Exige `structures.sectors.update` e o `If-Match` com a versao atual (ADR-017). O
        setor ativo e recusado com `SECTOR_ALREADY_ACTIVE`. A reativacao nao restaura
        vinculos com tipos de propriedade, usuarios ou responsaveis (`RN-ORG-71`).
        """

        _require(principal, SECTORS_UPDATE)
        current = self._get_for_write(sector_id, expected_version)

        active = current.activated(self._clock())
        self._repository.save(active, self._history_of(principal, active))
        self._audit(AuditAction.SECTOR_ACTIVATED, active, principal, correlation_id)

        return self._view(active)

    def _history_of(
        self,
        principal: Principal,
        changed: Sector,
        entries: Callable[..., Iterable[HistoryEntry]] = sector_entries,
    ) -> HistoryWriter:
        """Historico da gravacao do setor, com o instante gravado nela (SPEC-012, D3 e D5)."""

        return self._history_recorder.prepare(
            entries,
            actor_id=principal.user_id or "",
            occurred_at=changed.updated_at,
        )

    def _ensure_can_inactivate(self, sector_id: str) -> None:
        """Lanca o 409 `SECTOR_HAS_LINKED_USERS`; unico ponto do erro."""

        impact = self.assess_inactivation(sector_id)
        if impact.blocked:
            raise SectorHasLinkedUsersError(impact.details)

    def preview_inactivation(self, principal: Principal, sector_id: str) -> OperationImpact:
        """Consulta previa de `inactivate` (`getSectorInactivationImpact`, SPEC-010, D6).

        So leitura, sem trava e sem `If-Match`: a mesma permissao, as mesmas recusas do
        registro e a mesma avaliacao da inativacao, sem cancelar convites nem auditar.
        """

        _require(principal, SECTORS_UPDATE)

        if not self._get_existing(sector_id).is_active:
            raise SectorAlreadyInactiveError

        return self.assess_inactivation(sector_id)

    def assess_inactivation(self, sector_id: str) -> OperationImpact:
        """O que impede a inativacao e o que ela cancelaria ou retiraria (SPEC-010, D6).

        So o vinculo com tipo de propriedade impede; usuarios, convites, responsabilidades e
        cargos da lista do setor nao (ADR-052). Usada pela recusa e pela consulta previa, que
        conferem antes a permissao, o registro e a situacao dele. Sem resposta do Servico de
        Usuarios, lanca DependencyUnavailableError.
        """

        try:
            links = self._link_inspector.find_blocking_links(sector_id)
        except StructureLinkCountUnavailableError as exc:
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        return OperationImpact.assess(
            code=SectorHasLinkedUsersError.code,
            blocked=links.blocks_inactivation,
            blocking={"propertyTypes": list(links.property_types)},
            effects={
                "pendingInvitationsCount": links.pending_invitations_count,
                "removedJobTitlesCount": links.job_titles_count,
            },
        )

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: StatusFilter | None = None,
        search: str | None = None,
        presence: SectorPresence | None = None,
        sector_type: SectorType | None = None,
        sort_by: ListSortBy = ListSortBy.NAME,
        descending: bool = False,
    ) -> SectorListResult:
        """Lista os setores paginados, ordenados por nome e ascendentes por padrao.

        Sem `status`, so os ativos aparecem; com `inactive`, so os inativos; com `all`,
        ativos e inativos (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-170`; DEC-012). A busca procura o nome sem
        diferenciar caixa e acento. `presence` seleciona os setores vinculados ao tipo de
        propriedade correspondente (`hotels` e `headquarters`, ADR-017). Quando a pagina pedida passa da ultima e ha
        resultados, devolve a ultima pagina e o numero dela, como descreve o parametro
        `page` do contrato.
        """

        _require(principal, SECTORS_READ)

        search_text = normalize_search_text(search) if search else ""
        presence_ids = self._sector_ids_of(presence) if presence is not None else None

        statuses = sector_statuses(status)

        def fetch(offset: int, limit: int) -> Slice[Sector]:
            result = self._repository.list_page(
                SectorQuery(
                    statuses=statuses,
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
        # Uma contagem de colaboradores para a pagina inteira; o cliente divide em blocos.
        collaborators = (
            self._collaborators_or_none([sector.sector_id for sector in paged.items])
            if paged.items
            else {}
        )

        return SectorListResult(
            items=tuple(
                _derived_view(
                    sector,
                    types_by_sector.get(sector.sector_id, ()),
                    counts,
                    collaborators.get(sector.sector_id),
                )
                for sector in paged.items
            ),
            page=paged.page,
            page_size=paged.page_size,
            total_items=paged.total_items,
            total_pages=paged.total_pages,
        )

    def _view(self, sector: Sector) -> SectorView:
        """Setor com a presenca e o `propertiesCount` derivados dos vinculos (ADR-017).

        Conta as propriedades so quando o setor esta vinculado a algum tipo. O
        `collaboratorsCount` vem do Servico de Usuarios, ou None quando ele nao responde.
        """

        types = self._property_type_sectors.types_of_sector(sector.sector_id)
        counts = self._property_counter.count_by_type() if types else {}
        collaborators = self._collaborators_or_none([sector.sector_id])

        return _derived_view(sector, types, counts, collaborators.get(sector.sector_id))

    def _collaborators_or_none(self, sector_ids: Sequence[str]) -> Mapping[str, int]:
        """Colaboradores de cada setor; vazio quando o Servico de Usuarios nao responde.

        O setor continua sendo exibido, com `collaboratorsCount` null, quando a contagem
        falta (decisao de Eduardo Kipper em 2026-10-22, TASK-ORG-026). O cliente ja
        registra a falha no log estruturado (`dependency_failure`).
        """

        try:
            return self._collaborator_counter.count_by_sector(sector_ids)
        except SectorCollaboratorCountUnavailableError:
            return {}

    def presence_ranking(
        self,
        principal: Principal,
        metric: PresenceRankingMetric = PresenceRankingMetric.PROPERTIES,
        limit: int | None = None,
    ) -> PresenceRankingResult:
        """Ranking de presenca dos setores ativos da rede (`getSectorPresenceRanking`).

        So setores ativos participam, sem os filtros da listagem. A ordem e decrescente
        por `value`; no empate, vale a ordem por nome do cadastro (ordenacao estavel).
        `limit` corta a lista depois da ordenacao, e `max` e o maior valor da rede
        inteira. Com `collaborators` e o Servico de Usuarios fora do ar, todo `value` e o
        `max` sao None e a lista fica na ordem por nome (decisao de Eduardo Kipper em
        2026-10-22, TASK-ORG-026).
        """

        _require(principal, SECTORS_READ)

        sectors = self._all_sectors(statuses=frozenset({SectorStatus.ACTIVE}))
        types_by_sector = self._types_by_sector() if sectors else {}
        linked = any(sector.sector_id in types_by_sector for sector in sectors)
        counts = self._property_counter.count_by_type() if linked else {}
        views = [
            _derived_view(sector, types_by_sector.get(sector.sector_id, ()), counts)
            for sector in sectors
        ]

        if metric is PresenceRankingMetric.COLLABORATORS:
            collaborators = self._collaborators_for_ranking(
                [sector.sector_id for sector in sectors]
            )
            if collaborators is None:
                return PresenceRankingResult(
                    metric=metric,
                    items=tuple(
                        PresenceRankingItem(sector=view.sector, value=None)
                        for view in views[:limit]
                    ),
                    max=None,
                )
            values = [collaborators.get(view.sector.sector_id, 0) for view in views]
        else:
            values = [view.properties_count for view in views]

        # `sorted` e estavel: no empate, fica a ordem por nome da leitura.
        ranked = sorted(
            (
                PresenceRankingItem(sector=view.sector, value=value)
                for view, value in zip(views, values, strict=True)
            ),
            key=lambda item: item.value or 0,
            reverse=True,
        )

        return PresenceRankingResult(
            metric=metric,
            items=tuple(ranked[:limit]),
            max=ranked[0].value if ranked else 0,
        )

    def _collaborators_for_ranking(self, sector_ids: list[str]) -> Mapping[str, int] | None:
        """Colaboradores dos setores do ranking; None quando o Servico de Usuarios falha."""

        if not sector_ids:
            return {}

        try:
            return self._collaborator_counter.count_by_sector(sector_ids)
        except SectorCollaboratorCountUnavailableError:
            return None

    def _all_sectors(
        self,
        statuses: frozenset[SectorStatus],
        search_text: str | None = None,
        sector_type: SectorType | None = None,
        sector_ids: tuple[str, ...] | None = None,
    ) -> list[Sector]:
        """Todos os setores que casam com os filtros, por nome, lidos em blocos."""

        sectors: list[Sector] = []
        offset = 0

        while True:
            result = self._repository.list_page(
                SectorQuery(
                    statuses=statuses,
                    search_text=search_text,
                    sector_type=sector_type,
                    sector_ids=sector_ids,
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

        return sectors

    def _types_by_sector(self) -> dict[str, tuple[PropertyType, ...]]:
        """Tipos de propriedade de cada setor vinculado, com uma leitura por tipo."""

        by_sector: dict[str, list[PropertyType]] = {}
        for property_type in PropertyType:
            for sector_id in self._property_type_sectors.get(property_type).sector_ids:
                by_sector.setdefault(sector_id, []).append(property_type)

        return {sector_id: tuple(types) for sector_id, types in by_sector.items()}

    def export_report(
        self,
        principal: Principal,
        correlation_id: str | None = None,
        status: StatusFilter | None = None,
        search: str | None = None,
        presence: SectorPresence | None = None,
        sector_type: SectorType | None = None,
    ) -> bytes:
        """Gera o CSV localizado de todos os setores que casam com os filtros.

        Usa os mesmos filtros da listagem, mas sem paginacao: o relatorio traz todas as
        linhas, lidas em blocos. A coluna Propriedades traz o mesmo `propertiesCount` de
        `getSector`, que os filtros nao alteram (TASK-ORG-062); o setor sem tipo vinculado
        tem 0. A coluna Colaboradores traz a contagem do Servico de Usuarios
        (TASK-ORG-026) e sai vazia quando ele nao responde, como o `collaboratorsCount`
        null. A exportacao
        gera evento de auditoria da categoria Seguranca (ADR-008) com os filtros e o
        numero de linhas, depois que o arquivo esta pronto.
        """

        _require(principal, SECTORS_READ)

        search_text = normalize_search_text(search) if search else ""
        presence_ids = self._sector_ids_of(presence) if presence is not None else None
        sectors = self._all_sectors(
            statuses=sector_statuses(status),
            search_text=search_text or None,
            sector_type=sector_type,
            sector_ids=presence_ids,
        )

        types_by_sector = self._types_by_sector()
        # Uma contagem de propriedades para o relatorio inteiro, como na listagem.
        linked = any(sector.sector_id in types_by_sector for sector in sectors)
        counts = self._property_counter.count_by_type() if linked else {}
        collaborators = (
            self._collaborators_or_none([sector.sector_id for sector in sectors])
            if sectors
            else {}
        )
        rows = [
            (
                sector.name,
                SECTOR_TYPE_LABELS[sector.type],
                ", ".join(
                    SECTOR_PRESENCE_LABELS[_PRESENCE_OF[item]]
                    for item in types_by_sector.get(sector.sector_id, ())
                ),
                _count_cell(
                    _derived_view(
                        sector, types_by_sector.get(sector.sector_id, ()), counts
                    ).properties_count
                ),
                _count_cell(collaborators.get(sector.sector_id)),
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

    def _audit(
        self,
        action: AuditAction,
        sector: Sector,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            self._audit_event(action, sector, principal, correlation_id, metadata)
        )

    def _audit_event(
        self,
        action: AuditAction,
        sector: Sector,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        return AuditEvent(
            event_id=self._audit_event_id_factory(),
            action=action,
            resource_type=SECTOR_RESOURCE_TYPE,
            resource_id=sector.sector_id,
            user_id=principal.user_id,
            correlation_id=correlation_id,
            metadata=metadata or {},
            created_at=self._clock(),
        )


def _derived_view(
    sector: Sector,
    types: tuple[PropertyType, ...],
    counts: dict[PropertyType, int],
    collaborators_count: int | None = None,
) -> SectorView:
    """Setor com a presenca dos tipos vinculados e a soma das propriedades desses tipos.

    O setor esta em todas as propriedades dos tipos aos quais esta vinculado (ADR-017),
    entao o `propertiesCount` soma as propriedades nao inativas desses tipos.
    """

    if not types:
        return SectorView(sector=sector, collaborators_count=collaborators_count)

    return SectorView(
        sector=replace(sector, presence=tuple(_PRESENCE_OF[item] for item in types)),
        properties_count=sum(counts.get(item, 0) for item in types),
        collaborators_count=collaborators_count,
    )


def _count_cell(value: int | None) -> str:
    """Celula de contagem do CSV: vazia quando a contagem falta."""

    return "" if value is None else str(value)


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
