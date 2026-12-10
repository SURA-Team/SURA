"""Conversao dos cargos para o formato `JobTitle` do contrato."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from org_api.application.job_title_service import JobTitleListResult
from org_api.application.sector_job_title_service import SectorJobTitlesView
from org_api.domain.job_title import JobTitle


def present_job_title(job_title: JobTitle) -> dict[str, Any]:
    """Monta o objeto `JobTitle` do contrato, omitindo a descricao quando nao ha.

    `parentJobTitleId` sai sempre, com `null` no topo da arvore (TASK-ORG-057), e
    `updatedAt`, em UTC com `Z` (SPEC-007, D2).
    """

    body: dict[str, Any] = {
        "id": job_title.job_title_id,
        "code": job_title.code,
        "name": job_title.name,
        "status": job_title.status.value,
        "parentJobTitleId": job_title.parent_job_title_id,
        "updatedAt": _utc_iso(job_title.updated_at),
    }

    if job_title.data.description is not None:
        body["description"] = job_title.data.description

    return body


def present_job_title_ancestors(job_title_id: str, ancestors: tuple[JobTitle, ...]) -> dict[str, Any]:
    """`data` de `getJobTitleAncestors`, com `parentJobTitleId` em cada superior."""

    return {
        "jobTitleId": job_title_id,
        "ancestors": [present_job_title(ancestor) for ancestor in ancestors],
    }


def present_job_title_list(result: JobTitleListResult) -> dict[str, Any]:
    """Monta `data` da listagem, com `items` e `pagination`."""

    return {
        "items": [present_job_title(job_title) for job_title in result.items],
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def present_sector_job_titles(view: SectorJobTitlesView) -> dict[str, Any]:
    """Monta o objeto `SectorJobTitles` do contrato, com os cargos completos."""

    return {
        "sectorId": view.sector_id,
        "jobTitles": [present_job_title(job_title) for job_title in view.job_titles],
    }


def _utc_iso(value: datetime) -> str:
    """Instante em ISO 8601, em UTC e com `Z`; sem fuso, ja esta em UTC."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
