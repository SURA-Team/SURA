"""Conversao dos cargos para o formato `JobTitle` do contrato."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from org_api.application.aggregates import OMITTED, put_aggregate
from org_api.application.job_title_service import (
    JobTitleDetail,
    JobTitleListResult,
    LinkedUsers,
)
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
    """Monta `data` da listagem, com `items`, `indicators` e `pagination`."""

    items = []
    for job_title in result.items:
        item = present_job_title(job_title)
        counts = result.collaborators
        if counts is not OMITTED:
            item["collaboratorsCount"] = (
                None if counts is None else counts[job_title.job_title_id]
            )
        items.append(item)

    indicators: dict[str, Any] = {
        "activeCount": result.indicators.active_count,
        "inactiveCount": result.indicators.inactive_count,
        "totalCount": result.indicators.active_count + result.indicators.inactive_count,
    }
    put_aggregate(indicators, "collaboratorsCount", result.indicators.collaborators_count)

    return {
        "items": items,
        "indicators": indicators,
        "pagination": {
            "page": result.page,
            "pageSize": result.page_size,
            "totalItems": result.total_items,
            "totalPages": result.total_pages,
        },
    }


def present_job_title_detail(detail: JobTitleDetail) -> dict[str, Any]:
    """O `JobTitle` de `getJobTitle`, com os numeros e a previa (SPEC-011)."""

    body = present_job_title(detail.job_title)
    put_aggregate(body, "collaboratorsCount", detail.collaborators_count)
    put_aggregate(body, "propertiesCount", detail.properties_count)
    linked = detail.linked_users
    if linked is not OMITTED:
        body["linkedUsers"] = None if linked is None else _present_linked_users(linked)

    return body


def _present_linked_users(linked: LinkedUsers) -> dict[str, Any]:
    items = []
    for user in linked.items:
        item = {"id": user.user_id, "name": user.name}
        if user.property_name is not None:
            item["propertyName"] = user.property_name
        items.append(item)

    body: dict[str, Any] = {"items": items}
    if linked.total_count is not None:
        body["totalCount"] = linked.total_count

    return body


def present_sector_job_titles(view: SectorJobTitlesView) -> dict[str, Any]:
    """Monta o objeto `SectorJobTitles` do contrato, com os cargos completos."""

    job_titles = []
    for job_title in view.job_titles:
        body = present_job_title(job_title)
        counts = view.collaborators
        put_aggregate(
            body,
            "collaboratorsCount",
            counts.get(job_title.job_title_id) if isinstance(counts, dict) else counts,
        )
        job_titles.append(body)

    return {"sectorId": view.sector_id, "jobTitles": job_titles}


def _utc_iso(value: datetime) -> str:
    """Instante em ISO 8601, em UTC e com `Z`; sem fuso, ja esta em UTC."""

    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")
