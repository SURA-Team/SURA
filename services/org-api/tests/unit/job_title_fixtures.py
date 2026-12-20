"""Apoio dos testes de cargo: construtor de cargos de exemplo."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from history_support import HistoryNames, history_recorder
from invitation_cancellation_support import (
    FakeInvitationCanceller,
    RecordingCancellationFailureLog,
    build_cancellations,
)

from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.job_title_usage_inspector import JobTitleUsageInspector
from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryHistoryRepository,
    InMemoryJobTitleRepository,
)

BASE_TIME = datetime(2026, 10, 14, 9, 0, tzinfo=UTC)


def make_job_title(
    number: int,
    name: str | None = None,
    description: str | None = None,
    status: JobTitleStatus = JobTitleStatus.ACTIVE,
) -> JobTitle:
    """Cargo `number`, com codigo `CAR-000N` e criacao N minutos depois da base."""

    created_at = BASE_TIME + timedelta(minutes=number)
    job_title = JobTitle.new(
        job_title_id=f"job-title-{number}",
        code=f"CAR-{number:04d}",
        data=JobTitleData(name=name or f"Cargo {number}", description=description),
        created_at=created_at,
    )

    if status is JobTitleStatus.INACTIVE:
        return job_title.inactivate(updated_at=created_at)

    return job_title


@dataclass
class JobTitleContext:
    service: JobTitleService
    repository: InMemoryJobTitleRepository
    sequence: InMemoryCodeSequence
    audit: InMemoryAuditTrail
    canceller: FakeInvitationCanceller
    failure_log: RecordingCancellationFailureLog
    history: InMemoryHistoryRepository
    history_names: HistoryNames


def principal_with(*codes: str, user_id: str = "user-1") -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


ADMIN = principal_with(
    JOB_TITLES_READ,
    JOB_TITLES_CREATE,
    JOB_TITLES_UPDATE,
    JOB_TITLES_DELETE,
)


def build_job_title_context(
    usage_inspector: JobTitleUsageInspector | None = None,
) -> JobTitleContext:
    audit = InMemoryAuditTrail()
    canceller = FakeInvitationCanceller()
    failure_log = RecordingCancellationFailureLog()
    history = InMemoryHistoryRepository()
    history_names = HistoryNames()
    repository = InMemoryJobTitleRepository(history=history)
    sequence = InMemoryCodeSequence()
    counter = iter(range(1, 1000))
    service = JobTitleService(
        repository=repository,
        code_sequence=sequence,
        audit_trail=audit,
        cancellations=build_cancellations(audit, canceller, failure_log),
        history_recorder=history_recorder(history_names),
        usage_inspector=usage_inspector,
        job_title_id_factory=lambda: f"job-title-{next(counter)}",
        audit_event_id_factory=lambda: f"audit-{next(counter)}",
        clock=lambda: BASE_TIME,
    )
    return JobTitleContext(
        service=service,
        repository=repository,
        sequence=sequence,
        audit=audit,
        canceller=canceller,
        failure_log=failure_log,
        history=history,
        history_names=history_names,
    )
