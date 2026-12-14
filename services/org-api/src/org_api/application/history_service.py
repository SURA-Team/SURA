"""Consulta e exportacao do historico da Estrutura Organizacional (SPEC-012, D8 a D10).

A leitura nao consulta o Servico de Usuarios pelos nomes, que estao gravados nos itens
(FR-014); so o vinculo de quem tem a permissao apenas com escopo e consultado (ADR-007).
Consultar e exportar nao gravam item (`RN-ORG-153`).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    ExportLimitExceededError,
    JobTitleNotFoundError,
    PermissionDeniedError,
    PropertyNotFoundError,
    SectorNotFoundError,
)
from org_api.application.pagination import PagedResult, paginate
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.history_repository import (
    HistoryBlock,
    HistoryQuery,
    HistoryReader,
)
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.application.property_sector_service import existing_property_sector
from org_api.application.scope_checks import resolve_property_reach
from org_api.domain.audit import AuditAction, AuditCategory, AuditEvent
from org_api.domain.csv_report import csv_head, csv_rows
from org_api.domain.history import HistoryEntry, HistoryFilter
from org_api.domain.history_report import (
    HISTORY_REPORT_HEADER,
    history_report_file_name,
    history_report_rows,
)
from org_api.domain.permissions import HISTORY_READ, Principal
from org_api.domain.property_sector_managers import (
    PROPERTY_SECTOR_RESOURCE_TYPE,
    property_sector_resource_id,
)
from org_api.domain.scope import HistoryTarget, reach_of

# Itens do "Historico recente" do detalhe da propriedade (ADR-035).
RECENT_HISTORY_SIZE = 5
EXPORT_BLOCK_SIZE = 1000


@dataclass(frozen=True, slots=True)
class HistoryExport:
    """Arquivo pronto para enviar: o conteudo sai em blocos, lidos conforme o envio."""

    file_name: str
    content: Iterator[bytes]


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class HistoryService:
    """Orquestra alcance, existencia, leitura, exportacao e a auditoria da exportacao."""

    def __init__(
        self,
        history: HistoryReader,
        properties: PropertyRepository,
        sectors: SectorRepository,
        type_sectors: PropertyTypeSectorRepository,
        job_titles: JobTitleRepository,
        official_links: OfficialLinkReader,
        audit_trail: AuditTrail,
        export_max_items: int,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._history = history
        self._properties = properties
        self._sectors = sectors
        self._type_sectors = type_sectors
        self._job_titles = job_titles
        self._official_links = official_links
        self._audit_trail = audit_trail
        self._export_max_items = export_max_items
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def list_property(
        self,
        principal: Principal,
        property_id: str,
        wanted: HistoryFilter,
        page: int,
        page_size: int,
    ) -> PagedResult[HistoryEntry]:
        """`listPropertyHistory`: os itens da propriedade, ativa ou inativa."""

        self._require_property(principal, HistoryTarget.PROPERTY, property_id)
        if self._properties.get_by_id(property_id) is None:
            raise PropertyNotFoundError

        return self._page(
            HistoryQuery(HistoryTarget.PROPERTY, property_id=property_id, filter=wanted),
            page,
            page_size,
        )

    def list_sector(
        self,
        principal: Principal,
        sector_id: str,
        wanted: HistoryFilter,
        page: int,
        page_size: int,
    ) -> PagedResult[HistoryEntry]:
        """`listSectorHistory`: os itens do setor, que valem para todas as propriedades."""

        _require_unscoped(principal, HistoryTarget.SECTOR)
        if self._sectors.get_by_id(sector_id) is None:
            raise SectorNotFoundError

        return self._page(
            HistoryQuery(HistoryTarget.SECTOR, sector_id=sector_id, filter=wanted),
            page,
            page_size,
        )

    def list_job_title(
        self,
        principal: Principal,
        job_title_id: str,
        wanted: HistoryFilter,
        page: int,
        page_size: int,
    ) -> PagedResult[HistoryEntry]:
        """`listJobTitleHistory`; o cargo excluido responde `JOB_TITLE_NOT_FOUND`."""

        _require_unscoped(principal, HistoryTarget.JOB_TITLE)
        if self._job_titles.get_by_id(job_title_id) is None:
            raise JobTitleNotFoundError

        return self._page(
            HistoryQuery(HistoryTarget.JOB_TITLE, job_title_id=job_title_id, filter=wanted),
            page,
            page_size,
        )

    def list_property_sector(
        self,
        principal: Principal,
        property_id: str,
        sector_id: str,
        wanted: HistoryFilter,
        page: int,
        page_size: int,
    ) -> PagedResult[HistoryEntry]:
        """`listPropertySectorHistory`: os itens do setor e os daquele par."""

        query, _ = self._property_sector(principal, property_id, sector_id, wanted)

        return self._page(query, page, page_size)

    def recent_of_property(
        self, principal: Principal, property_id: str
    ) -> tuple[HistoryEntry, ...] | None:
        """Os itens mais recentes, para `history` de `getProperty` (D10).

        None quando quem consulta nao tem a permissao no alcance da propriedade ou quando o
        vinculo nao pode ser consultado: o campo e omitido, e o detalhe nao cai por isso.
        Quem chama ja conferiu que a propriedade existe.
        """

        try:
            self._require_property(principal, HistoryTarget.PROPERTY, property_id)
        except (PermissionDeniedError, DependencyUnavailableError):
            return None

        return self._history.read_block(
            HistoryQuery(HistoryTarget.PROPERTY, property_id=property_id), RECENT_HISTORY_SIZE
        ).entries

    def export_property_sector(
        self,
        principal: Principal,
        property_id: str,
        sector_id: str,
        wanted: HistoryFilter,
        correlation_id: str | None = None,
    ) -> HistoryExport:
        """`exportPropertySectorHistory`: todos os itens do filtro em CSV (D9).

        Acima do teto, recusa sem arquivo parcial. O primeiro bloco e lido e o evento de
        auditoria e emitido antes de devolver o conteudo: a falha do banco ou da trilha vira
        resposta de erro, e nenhum byte sai sem o registro. O maior `sequence` da contagem
        limita a leitura, entao a quantidade de linhas auditada e a do arquivo, menos quando
        uma gravacao simultanea termina entre a contagem e a leitura (limite aceito na D9).
        """

        query, sector_name = self._property_sector(principal, property_id, sector_id, wanted)
        totals = self._history.totals(query)
        if totals.items > self._export_max_items:
            raise ExportLimitExceededError

        first = (
            self._history.read_block(query, EXPORT_BLOCK_SIZE, last_sequence=totals.last_sequence)
            if totals.last_sequence is not None
            else HistoryBlock((), None)
        )
        now = self._clock()
        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=AuditAction.PROPERTY_SECTOR_HISTORY_EXPORTED,
                resource_type=PROPERTY_SECTOR_RESOURCE_TYPE,
                resource_id=property_sector_resource_id(property_id, sector_id),
                user_id=principal.user_id,
                correlation_id=correlation_id,
                category=AuditCategory.SECURITY,
                metadata={"filters": _audited_filters(wanted), "rowCount": totals.rows},
                created_at=now,
            )
        )

        return HistoryExport(
            file_name=history_report_file_name(sector_name, now),
            content=self._export_content(query, first, totals.last_sequence),
        )

    def _export_content(
        self, query: HistoryQuery, block: HistoryBlock, last_sequence: int | None
    ) -> Iterator[bytes]:
        yield csv_head(HISTORY_REPORT_HEADER) + csv_rows(history_report_rows(block.entries))

        while block.next_after is not None:
            block = self._history.read_block(
                query, EXPORT_BLOCK_SIZE, after=block.next_after, last_sequence=last_sequence
            )
            if block.entries:
                yield csv_rows(history_report_rows(block.entries))

    def _page(self, query: HistoryQuery, page: int, page_size: int) -> PagedResult[HistoryEntry]:
        return paginate(
            lambda offset, limit: self._history.list_page(query, offset, limit), page, page_size
        )

    def _property_sector(
        self, principal: Principal, property_id: str, sector_id: str, wanted: HistoryFilter
    ) -> tuple[HistoryQuery, str]:
        """A consulta do par, com o alcance e a existencia conferidos, e o nome do setor."""

        self._require_property(principal, HistoryTarget.PROPERTY_SECTOR, property_id)
        _, sector = existing_property_sector(
            self._properties, self._sectors, self._type_sectors, property_id, sector_id
        )
        query = HistoryQuery(
            HistoryTarget.PROPERTY_SECTOR,
            property_id=property_id,
            sector_id=sector_id,
            filter=wanted,
        )

        return query, sector.name

    def _require_property(
        self, principal: Principal, target: HistoryTarget, property_id: str
    ) -> None:
        """Alcance antes da existencia: com escopo, outra propriedade, exista ou nao, e 403
        (DEC-016, q1); com o vinculo indisponivel, 503."""

        reach = resolve_property_reach(principal, HISTORY_READ, self._official_links)
        if not reach.covers_history(target, property_id):
            raise PermissionDeniedError(HISTORY_READ)


def _require_unscoped(principal: Principal, target: HistoryTarget) -> None:
    """Setor e cargo nao pertencem a uma so propriedade: a permissao so com escopo e
    recusada sem consultar o vinculo (D8)."""

    reach = reach_of(principal.scopes_of(HISTORY_READ), None)
    if reach is None or not reach.covers_history(target):
        raise PermissionDeniedError(HISTORY_READ)


def _audited_filters(wanted: HistoryFilter) -> dict[str, Any]:
    """Os filtros aplicados, com os nomes dos parametros; o que nao veio fica de fora."""

    filters: dict[str, Any] = {}
    if wanted.occurred_from is not None:
        filters["occurredFrom"] = wanted.occurred_from.isoformat()
    if wanted.occurred_to is not None:
        filters["occurredTo"] = wanted.occurred_to.isoformat()
    if wanted.actions:
        filters["action"] = [action.value for action in wanted.actions]

    return filters
