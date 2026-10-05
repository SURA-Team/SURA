"""Rotas HTTP de setores (FEAT-ORG-003), sob o prefixo /api/v1 do ADR-012.

Nesta entrega, so `listSectors` e `createSector`. Detalhe, edicao e inativacao de
setor dependem da TASK-DOC-038, que as define no contrato.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import (
    get_correlation_id,
    get_principal,
    get_sector_service,
)
from org_api.api.schemas.sector import SectorInput, SectorListQuery
from org_api.api.sector_presenters import present_sector, present_sector_list
from org_api.application.sector_service import SectorService
from org_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/sectors", tags=["Setores"])

ServiceDep = Annotated[SectorService, Depends(get_sector_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]


@router.get("", operation_id="listSectors")
def list_sectors(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    query = SectorListQuery.model_validate(dict(request.query_params))
    result = service.list(principal, page=query.page, page_size=query.pageSize)

    return build_success_response(present_sector_list(result))


@router.post("", operation_id="createSector", status_code=status.HTTP_201_CREATED)
def create_sector(
    body: SectorInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create(
        principal,
        name=body.name,
        sector_type=body.type,
        job_title_ids=tuple(body.jobTitleIds),
        correlation_id=correlation_id,
    )

    return build_success_response(present_sector(view))
