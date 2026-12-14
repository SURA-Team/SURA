"""Rotas HTTP dos setores de um tipo de propriedade (TASK-ORG-002), sob /api/v1 (ADR-012).

A leitura devolve o `ETag` da versao da lista, e a substituicao exige essa versao em
`If-Match` (ADR-017).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.completed_operation import (
    CompletedOperationResponse,
    build_completed_operation_response,
)
from org_api.api.dependencies import (
    get_correlation_id,
    get_principal,
    get_property_type_sector_service,
)
from org_api.api.etag import format_etag, parse_if_match
from org_api.api.property_type_presenters import present_property_type_sectors
from org_api.api.schemas.property_type_sectors import PropertyTypeSectorsInput
from org_api.application.property_type_sector_service import (
    PropertyTypeSectorService,
    PropertyTypeSectorsView,
)
from org_api.domain.permissions import Principal
from org_api.domain.property import PropertyType

router = APIRouter(prefix="/api/v1/property-types", tags=["Propriedades"])

ServiceDep = Annotated[PropertyTypeSectorService, Depends(get_property_type_sector_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]
IfMatchDep = Annotated[str | None, Header(alias="If-Match")]


@router.get("/{property_type}/sectors", operation_id="getPropertyTypeSectors")
def get_property_type_sectors(
    property_type: PropertyType,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return _with_etag(response, service.get(principal, property_type))


@router.put("/{property_type}/sectors", operation_id="replacePropertyTypeSectors")
def replace_property_type_sectors(
    property_type: PropertyType,
    body: PropertyTypeSectorsInput,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> CompletedOperationResponse:
    view = service.replace(
        principal,
        property_type,
        body.sectorIds,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    response.headers["ETag"] = format_etag(view.version)

    return build_completed_operation_response(
        present_property_type_sectors(view), view.cancelled_invitations_count
    )


def _with_etag(response: Response, view: PropertyTypeSectorsView) -> SuccessResponse:
    response.headers["ETag"] = format_etag(view.version)

    return build_success_response(present_property_type_sectors(view))
