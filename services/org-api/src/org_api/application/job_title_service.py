"""Casos de uso do catalogo de cargos (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    JobTitleNotFoundError,
    PermissionDeniedError,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.job_title_usage_inspector import (
    JobTitleUsageInspector,
    NoJobTitleUsageInspector,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.job_title import (
    JobTitle,
    JobTitleData,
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
