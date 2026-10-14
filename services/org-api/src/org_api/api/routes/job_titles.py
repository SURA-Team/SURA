"""Rotas HTTP do catalogo de cargos (TASK-ORG-004), sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import (
    get_correlation_id,
    get_job_title_service,
    get_principal,
)
from org_api.api.job_title_presenters import present_job_title, present_job_title_list
from org_api.api.schemas.job_title import JobTitleInput, JobTitleListQuery, SortOrder
from org_api.application.job_title_service import JobTitleService
from org_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/job-titles", tags=["Cargos"])

ServiceDep = Annotated[JobTitleService, Depends(get_job_title_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]


@router.get("", operation_id="listJobTitles")
def list_job_titles(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    query = JobTitleListQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal,
        page=query.page,
        page_size=query.pageSize,
        status=query.status,
        search=query.search,
        sort_by=query.sortBy,
        descending=query.sortOrder is SortOrder.DESC,
    )

    return build_success_response(present_job_title_list(result))


@router.post("", operation_id="createJobTitle", status_code=status.HTTP_201_CREATED)
def create_job_title(
    body: JobTitleInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    job_title = service.create(principal, body.to_domain(), correlation_id=correlation_id)

    return build_success_response(present_job_title(job_title))


@router.get("/{job_title_id}", operation_id="getJobTitle")
def get_job_title(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return build_success_response(present_job_title(service.get(principal, job_title_id)))
