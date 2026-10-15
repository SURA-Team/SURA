"""Rotas HTTP de propriedades (FEAT-ORG-001), sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import (
    get_correlation_id,
    get_principal,
    get_property_service,
)
from org_api.api.etag import format_etag, parse_if_match
from org_api.api.presenters import present_property, present_property_list
from org_api.api.schemas.listing import SortOrder
from org_api.api.schemas.property import (
    PropertyInput,
    PropertyListQuery,
    PropertyUpdateInput,
)
from org_api.application.property_service import PropertyService, PropertyView
from org_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/properties", tags=["Propriedades"])

ServiceDep = Annotated[PropertyService, Depends(get_property_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]
IfMatchDep = Annotated[str | None, Header(alias="If-Match")]


@router.get("", operation_id="listProperties")
def list_properties(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    query = PropertyListQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal,
        page=query.page,
        page_size=query.pageSize,
        status=query.status,
        search=query.search,
        property_type=query.type,
        region=query.region,
        sort_by=query.sortBy,
        descending=query.sortOrder is SortOrder.DESC,
    )

    return build_success_response(present_property_list(result))


@router.post("", operation_id="createProperty", status_code=status.HTTP_201_CREATED)
def create_property(
    body: PropertyInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    view = service.create(principal, body.to_domain(), correlation_id=correlation_id)

    return build_success_response(present_property(view))


@router.get("/{property_id}", operation_id="getProperty")
def get_property(
    property_id: str,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return _with_etag(response, service.get(principal, property_id))


@router.put("/{property_id}", operation_id="updateProperty")
def update_property(
    property_id: str,
    body: PropertyUpdateInput,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    view = service.update(
        principal,
        property_id,
        body.to_domain(),
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    return _with_etag(response, view)


@router.post("/{property_id}/inactivate", operation_id="inactivateProperty")
def inactivate_property(
    property_id: str,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    view = service.inactivate(
        principal,
        property_id,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    return _with_etag(response, view)


def _with_etag(response: Response, view: PropertyView) -> SuccessResponse:
    """Devolve a propriedade com o `ETag` da versao atual, para o `If-Match` seguinte."""

    response.headers["ETag"] = format_etag(view.property.version)

    return build_success_response(present_property(view))
