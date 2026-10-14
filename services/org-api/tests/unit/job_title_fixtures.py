"""Apoio dos testes de cargo: construtor de cargos de exemplo."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from org_api.domain.job_title import JobTitle, JobTitleData, JobTitleStatus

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
