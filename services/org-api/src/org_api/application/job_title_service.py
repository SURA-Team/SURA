"""Casos de uso do catalogo de cargos (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    JobTitleNotFoundError,
    PermissionDeniedError,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.job_title_repository import (
    JobTitleQuery,
    JobTitleRepository,
    JobTitleSortBy,
)
from org_api.application.ports.job_title_usage_inspector import (
    JobTitleUsageInspector,
    NoJobTitleUsageInspector,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.job_title import (
    JobTitle,
    JobTitleData,
    JobTitleStatus,
    format_job_title_code,
    normalize_job_title_name,
)
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    Principal,
)

JOB_TITLE_RESOURCE_TYPE = "job_title"


@dataclass(frozen=True, slots=True)
class JobTitleListResult:
    """Pagina de cargos no formato de `Pagination` do contrato."""

    items: tuple[JobTitle, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


def _new_job_title_id() -> str:
    return f"job-title-{uuid4()}"


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class JobTitleService:
    """Orquestra autorizacao, regras, persistencia e auditoria dos cargos."""

    def __init__(
        self,
        repository: JobTitleRepository,
        code_sequence: CodeSequence,
        audit_trail: AuditTrail,
        usage_inspector: JobTitleUsageInspector | None = None,
        job_title_id_factory: Callable[[], str] = _new_job_title_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._repository = repository
        self._code_sequence = code_sequence
        self._audit_trail = audit_trail
        self._usage_inspector = usage_inspector or NoJobTitleUsageInspector()
        self._job_title_id_factory = job_title_id_factory
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def create(
        self,
        principal: Principal,
        data: JobTitleData,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """Cadastra um cargo ativo, com nome inedito e codigo gerado (`RN-ORG-106` e `RN-ORG-109`).

        O codigo so e gerado depois das validacoes, para que um nome repetido nao gaste
        um numero da sequencia.
        """

        _require(principal, JOB_TITLES_CREATE)

        if self._repository.get_by_name_key(normalize_job_title_name(data.name)) is not None:
            raise JobTitleAlreadyExistsError

        job_title = JobTitle.new(
            job_title_id=self._job_title_id_factory(),
            code=format_job_title_code(self._code_sequence.next_value()),
            data=data,
            created_at=self._clock(),
        )
        self._repository.save(job_title)
        self._audit(AuditAction.JOB_TITLE_CREATED, job_title, principal, correlation_id)

        return job_title

    def get(self, principal: Principal, job_title_id: str) -> JobTitle:
        """Consulta um cargo, ativo ou inativo (`RN-ORG-167`)."""

        _require(principal, JOB_TITLES_READ)

        return self._get_existing(job_title_id)

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: JobTitleStatus | None = None,
        search: str | None = None,
        sort_by: JobTitleSortBy = JobTitleSortBy.NAME,
        descending: bool = False,
    ) -> JobTitleListResult:
        """Lista o catalogo, paginado e ordenado por nome, ascendente, por padrao.

        Sem `status`, so os cargos ativos aparecem; com `inactive`, so os inativos
        (`RN-ORG-167`, `RN-ORG-168` e `RN-ORG-170`). A busca e por trecho do nome, sem
        diferenciar caixa. Pagina alem da ultima devolve a ultima, como o parametro
        `page` do contrato.

        PENDENTE: o filtro `sectorType` do contrato nao existe aqui. O cargo nao tem
        tipo de setor e o contrato ainda nao define a base do filtro.
        """

        _require(principal, JOB_TITLES_READ)

        query = JobTitleQuery(
            status=status or JobTitleStatus.ACTIVE,
            search=search.strip() if search and search.strip() else None,
            sort_by=sort_by,
            descending=descending,
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        result = self._repository.list_page(query)
        total_pages = math.ceil(result.total_items / page_size)
        effective_page = page

        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._repository.list_page(
                JobTitleQuery(
                    status=query.status,
                    search=query.search,
                    sort_by=query.sort_by,
                    descending=query.descending,
                    offset=(total_pages - 1) * page_size,
                    limit=page_size,
                )
            )

        return JobTitleListResult(
            items=result.items,
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
        )

    def update(
        self,
        principal: Principal,
        job_title_id: str,
        data: JobTitleData,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """Troca o nome e a descricao do cargo, mesmo com ocupantes ativos (`RN-ORG-103`).

        O codigo, a situacao e os vinculos nao mudam (`RN-ORG-104`).
        """

        _require(principal, JOB_TITLES_UPDATE)

        current = self._get_existing(job_title_id)
        owner = self._repository.get_by_name_key(normalize_job_title_name(data.name))
        if owner is not None and owner.job_title_id != current.job_title_id:
            raise JobTitleAlreadyExistsError

        updated = current.with_data(data, updated_at=self._clock())
        self._repository.save(updated)
        self._audit(AuditAction.JOB_TITLE_UPDATED, updated, principal, correlation_id)

        return updated

    def _get_existing(self, job_title_id: str) -> JobTitle:
        job_title = self._repository.get_by_id(job_title_id)

        if job_title is None:
            raise JobTitleNotFoundError

        return job_title

    def _audit(
        self,
        action: AuditAction,
        job_title: JobTitle,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=action,
                resource_type=JOB_TITLE_RESOURCE_TYPE,
                resource_id=job_title.job_title_id,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                created_at=self._clock(),
            )
        )


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
