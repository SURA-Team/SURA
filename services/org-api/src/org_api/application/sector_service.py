"""Casos de uso de cadastro e listagem de setores (FEAT-ORG-003, TASK-ORG-009).

Detalhe, edicao e inativacao de setor ainda nao estao no contrato: dependem da
TASK-DOC-038 e, para os vinculos com propriedades e a inativacao dos cargos, da
TASK-ORG-002 e da TASK-ORG-004.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    PermissionDeniedError,
    SectorAlreadyExistsError,
    UnknownJobTitlesError,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.job_title_catalog import JobTitleCatalog
from org_api.application.ports.sector_repository import SectorRepository
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.job_title import JobTitleRef
from org_api.domain.permissions import SECTORS_CREATE, SECTORS_READ, Principal
from org_api.domain.sector import Sector, SectorType
from org_api.domain.sector_name import normalize_sector_name

SECTOR_RESOURCE_TYPE = "sector"


@dataclass(frozen=True, slots=True)
class SectorView:
    """Setor com os dados que vem de fora do proprio cadastro.

    `properties_count` e 0 enquanto o vinculo de setores a propriedade (TASK-ORG-002)
    nao existe. `collaborators_count` e None: a contagem por setor vem do Servico de
    Usuarios (ADR-016), ainda sem cliente. `job_titles` so e preenchido na resposta de
    cadastro, como diz o contrato.
    """

    sector: Sector
    properties_count: int = 0
    collaborators_count: int | None = None
    job_titles: tuple[JobTitleRef, ...] | None = None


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
        sector_id_factory: Callable[[], str] = _new_sector_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._job_title_catalog = job_title_catalog
        self._audit_trail = audit_trail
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

    def list(self, principal: Principal, page: int, page_size: int) -> SectorListResult:
        """Lista os setores paginados, ativos primeiro (`RN-ORG-170`).

        Quando a pagina pedida passa da ultima e ha resultados, devolve a ultima pagina
        e o numero dela, como descreve o parametro `page` do contrato.
        """

        _require(principal, SECTORS_READ)

        effective_page = page
        result = self._repository.list_page(offset=(page - 1) * page_size, limit=page_size)
        total_pages = math.ceil(result.total_items / page_size)

        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._repository.list_page(
                offset=(total_pages - 1) * page_size,
                limit=page_size,
            )

        return SectorListResult(
            items=tuple(SectorView(sector=sector) for sector in result.items),
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
        )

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


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
