"""Rotas HTTP de propriedades (FEAT-ORG-001), sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Header, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ValidationError
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.completed_operation import (
    CompletedOperationResponse,
    build_completed_operation_response,
)
from org_api.api.dependencies import (
    get_address_lookup_service,
    get_company_lookup_service,
    get_correlation_id,
    get_history_service,
    get_principal,
    get_property_form_service,
    get_property_sector_service,
    get_property_service,
    get_structure_lookup_queries,
)
from org_api.api.etag import format_etag, parse_if_match
from org_api.api.history_presenters import present_history_page
from org_api.api.internal_auth import require_internal_consumer
from org_api.api.operation_impact_presenters import present_operation_impact
from org_api.api.presenters import (
    present_linked_user_list,
    present_property,
    present_property_list,
)
from org_api.api.property_form_presenters import present_form_options, present_managers
from org_api.api.property_sector_presenters import (
    present_property_sector_detail,
    present_property_sector_managers,
)
from org_api.api.schemas.history import (
    HistoryExportQuery,
    HistoryListQuery,
    parse_history_query,
)
from org_api.api.schemas.listing import SortOrder, reject_repeated_query_params
from org_api.api.schemas.operation_impact import (
    InactivationImpactQuery,
    parse_repeated_query,
)
from org_api.api.schemas.property import (
    CompanyLookupQuery,
    PropertyActivateInput,
    PropertyAddressLookupQuery,
    PropertyFormOptionsQuery,
    PropertyInput,
    PropertyLinkedUsersQuery,
    PropertyListQuery,
    PropertyManagersQuery,
    PropertySectorManagersInput,
    PropertyUpdateInput,
)
from org_api.api.schemas.structure_lookup import parse_lookup_ids
from org_api.application.address_lookup_service import AddressLookupService
from org_api.application.company_lookup_service import CompanyLookupService
from org_api.application.history_service import HistoryService
from org_api.application.property_form_service import PropertyFormService
from org_api.application.property_sector_service import (
    PropertySectorManagersView,
    PropertySectorService,
)
from org_api.application.property_service import PropertyService, PropertyView
from org_api.application.structure_lookup_queries import StructureLookupQueries
from org_api.domain.csv_report import CSV_MEDIA_TYPE
from org_api.domain.history import HistoryEntry
from org_api.domain.permissions import Principal
from org_api.domain.property import Property
from org_api.domain.property_sector_managers import SectorManagerRequest

router = APIRouter(prefix="/api/v1/properties", tags=["Propriedades"])

ServiceDep = Annotated[PropertyService, Depends(get_property_service)]
FormServiceDep = Annotated[PropertyFormService, Depends(get_property_form_service)]
SectorServiceDep = Annotated[PropertySectorService, Depends(get_property_sector_service)]
HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]
CompanyLookupDep = Annotated[CompanyLookupService, Depends(get_company_lookup_service)]
AddressLookupDep = Annotated[AddressLookupService, Depends(get_address_lookup_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]
LookupQueriesDep = Annotated[StructureLookupQueries, Depends(get_structure_lookup_queries)]
IfMatchDep = Annotated[str | None, Header(alias="If-Match")]


@router.get("", operation_id="listProperties")
def list_properties(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    reject_repeated_query_params(request)
    query = PropertyListQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal,
        page=query.page,
        page_size=query.pageSize,
        status=query.status,
        search=query.search,
        property_type=query.type,
        region=query.region.value if query.region else None,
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


# As rotas fixas vem antes de `/{property_id}`, para `form-options` e `managers` nao serem
# tratados como identificador (TASK-ORG-020).
@router.get("/form-options", operation_id="getPropertyFormOptions")
def get_property_form_options(
    request: Request,
    service: FormServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    _validate_query(PropertyFormOptionsQuery, request)

    return build_success_response(present_form_options(service.form_options(principal)))


@router.get(
    "/lookup",
    operation_id="lookupPropertiesByIds",
    tags=["Interno"],
    dependencies=[Depends(require_internal_consumer("lookupPropertiesByIds"))],
)
def lookup_properties_by_ids(request: Request, queries: LookupQueriesDep) -> SuccessResponse:
    """Propriedades por identificador, em qualquer situacao, para o Servico de Chat.

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031),
    conferido antes da validacao dos `id`. Declarada antes de `/{property_id}` (SPEC-022).
    """

    properties = queries.lookup_properties(parse_lookup_ids(request))

    return build_success_response({"items": [_present_lookup_item(p) for p in properties]})


@router.get("/company-lookup", operation_id="lookupCompanyByDocument")
def lookup_company_by_document(
    request: Request,
    service: CompanyLookupDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    """Nome sugerido pelo CNPJ, pela BrasilAPI (ADR-033, TASK-ORG-054).

    O token e conferido antes da validacao, entao a consulta sem token responde 401 mesmo
    com o CNPJ invalido. CNPJ invalido responde 400 sem consultar a BrasilAPI.
    Declarada antes de `/{property_id}`.
    """

    query = _validate_query(CompanyLookupQuery, request)
    # O schema ja devolve o CNPJ sem mascara e em maiusculas (SPEC-021, pesquisa D7).
    company = service.lookup(principal, query.document, correlation_id=correlation_id)

    return build_success_response(
        {"document": company.document, "suggestedName": company.suggested_name}
    )


@router.get("/address-lookup", operation_id="lookupPropertyAddressByPostalCode")
def lookup_property_address_by_postal_code(
    request: Request,
    service: AddressLookupDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    """Endereco pelo CEP, pelo ViaCEP (SPEC-005, D4; ADR-027 e DOC-058).

    O token e conferido antes da validacao, entao a consulta sem token responde 401 mesmo
    com o CEP invalido. CEP invalido responde 400 sem consultar o ViaCEP.
    Declarada antes de `/{property_id}`.
    """

    query = _validate_query(PropertyAddressLookupQuery, request)
    # O schema ja devolve o CEP so com os 8 digitos (SPEC-021).
    address = service.lookup(principal, query.postalCode, correlation_id=correlation_id)

    return build_success_response(
        {
            "postalCode": address.postal_code,
            "street": address.street,
            "district": address.district,
            "city": address.city,
            "stateCode": address.state_code,
        }
    )


@router.get("/managers", operation_id="listPropertyManagers")
def list_property_managers(
    request: Request,
    service: FormServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    query = _validate_query(PropertyManagersQuery, request)
    managers = service.list_managers(
        principal, query=query.query, limit=query.limit, property_id=query.propertyId
    )

    return build_success_response(present_managers(managers))


@router.get("/{property_id}", operation_id="getProperty")
def get_property(
    property_id: str,
    response: Response,
    service: ServiceDep,
    history: HistoryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """O detalhe, com os itens mais recentes do historico para quem pode ve-lo (SPEC-012)."""

    view = service.get(principal, property_id)

    return _with_etag(response, view, history.recent_of_property(principal, property_id))


@router.get("/{property_id}/linked-users", operation_id="listPropertyLinkedUsers")
def list_property_linked_users(
    property_id: str,
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Colaboradores vinculados a propriedade, so leitura (ADR-016, TASK-ORG-056)."""

    query = _validate_query(PropertyLinkedUsersQuery, request)
    result = service.list_linked_users(
        principal,
        property_id,
        page=query.page,
        page_size=query.pageSize,
        sector_id=query.sectorId,
        search=query.search,
    )

    return build_success_response(present_linked_user_list(result))


@router.get("/{property_id}/history", operation_id="listPropertyHistory")
def list_property_history(
    property_id: str,
    request: Request,
    service: HistoryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Historico da propriedade, do mais novo para o mais antigo (SPEC-012)."""

    query = parse_history_query(HistoryListQuery, request)
    result = service.list_property(
        principal, property_id, query.to_domain(), page=query.page, page_size=query.pageSize
    )

    return build_success_response(present_history_page(result))


@router.get("/{property_id}/sectors/{sector_id}", operation_id="getPropertySector")
def get_property_sector(
    property_id: str,
    sector_id: str,
    response: Response,
    service: SectorServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Setor dentro da propriedade (SPEC-009), com o `ETag` da lista de responsaveis."""

    view = service.get_detail(principal, property_id, sector_id)
    response.headers["ETag"] = format_etag(view.managers.version)

    return build_success_response(present_property_sector_detail(view))


@router.get(
    "/{property_id}/sectors/{sector_id}/managers", operation_id="getPropertySectorManagers"
)
def get_property_sector_managers(
    property_id: str,
    sector_id: str,
    response: Response,
    service: SectorServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return _with_sector_managers_etag(
        response, service.get_managers(principal, property_id, sector_id)
    )


@router.get(
    "/{property_id}/sectors/{sector_id}/history", operation_id="listPropertySectorHistory"
)
def list_property_sector_history(
    property_id: str,
    sector_id: str,
    request: Request,
    service: HistoryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Itens do setor e as trocas de responsaveis dele nesta propriedade (SPEC-012)."""

    query = parse_history_query(HistoryListQuery, request)
    result = service.list_property_sector(
        principal,
        property_id,
        sector_id,
        query.to_domain(),
        page=query.page,
        page_size=query.pageSize,
    )

    return build_success_response(present_history_page(result))


@router.get(
    "/{property_id}/sectors/{sector_id}/history/export",
    operation_id="exportPropertySectorHistory",
)
def export_property_sector_history(
    property_id: str,
    sector_id: str,
    request: Request,
    service: HistoryServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> StreamingResponse:
    """O CSV em fluxo, sem o envelope JSON (ADR-018; SPEC-012, D9).

    O que pode recusar a exportacao acontece antes de devolver a resposta.
    """

    query = parse_history_query(HistoryExportQuery, request)
    export = service.export_property_sector(
        principal, property_id, sector_id, query.to_domain(), correlation_id=correlation_id
    )

    return StreamingResponse(
        export.content,
        media_type=CSV_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{export.file_name}"'},
    )


_INVALID_JSON = object()


async def read_raw_json_body(request: Request) -> Any:
    """Corpo lido sem validar: a troca o valida depois de 403, 404 e 428 (research D8)."""

    raw = await request.body()
    if not raw:
        return None

    try:
        return json.loads(raw)
    except ValueError:
        return _INVALID_JSON


@router.put(
    "/{property_id}/sectors/{sector_id}/managers",
    operation_id="replacePropertySectorManagers",
)
def replace_property_sector_managers(
    property_id: str,
    sector_id: str,
    response: Response,
    service: SectorServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    raw_body: Annotated[Any, Depends(read_raw_json_body)],
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    """Substitui a lista de responsaveis do setor na propriedade (SPEC-009).

    A ordem das respostas e a da pesquisa, D8: 401, 403, 404, 428, 400 do corpo, 409,
    412, 400 do responsavel conferido e 503. Por isso o corpo e validado aqui, entre as
    duas partes do caso de uso, e nao pelo FastAPI antes da rota.
    """

    target = service.target_for_replace(
        principal, property_id, sector_id, parse_if_match(if_match)
    )
    view = service.replace(
        principal, target, _sector_managers_body(raw_body), correlation_id=correlation_id
    )

    return _with_sector_managers_etag(response, view)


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
) -> CompletedOperationResponse:
    view = service.inactivate(
        principal,
        property_id,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    response.headers["ETag"] = format_etag(view.property.version)

    return build_completed_operation_response(
        present_property(view), view.cancelled_invitations_count
    )


@router.get("/{property_id}/inactivation-impact", operation_id="getPropertyInactivationImpact")
def get_property_inactivation_impact(
    property_id: str,
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Consulta previa de `inactivateProperty`, so leitura (SPEC-010, FR-017)."""

    parse_repeated_query(InactivationImpactQuery, request)
    impact = service.preview_inactivation(principal, property_id)

    return build_success_response(present_operation_impact(impact))


@router.post("/{property_id}/activate", operation_id="activateProperty")
def activate_property(
    property_id: str,
    body: PropertyActivateInput,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    """Reativa a propriedade inativa como `active` (TASK-ORG-023)."""

    view = service.activate(
        principal,
        property_id,
        managers=body.managers_to_domain(),
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    return _with_etag(response, view)


def _validate_query[ModelT: BaseModel](model: type[ModelT], request: Request) -> ModelT:
    """Valida a query string marcando a origem `query` no erro, para que o campo chamado
    `query` de `listPropertyManagers` apareca em `details.field`."""

    try:
        return model.model_validate(dict(request.query_params))
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc


def _sector_managers_body(raw_body: Any) -> tuple[SectorManagerRequest, ...]:
    """Valida o corpo com `PropertySectorManagersInput`, marcando a origem `body` no erro."""

    if raw_body is _INVALID_JSON:
        raise RequestValidationError(
            [{"type": "json_invalid", "loc": ("body",), "msg": "JSON invalido", "input": None}]
        )

    try:
        return PropertySectorManagersInput.model_validate(raw_body).to_domain()
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("body", *error["loc"])} for error in exc.errors()]
        ) from exc


def _with_sector_managers_etag(
    response: Response, view: PropertySectorManagersView
) -> SuccessResponse:
    """O `ETag` e a versao da lista do par, separada da versao da propriedade (ADR-017)."""

    response.headers["ETag"] = format_etag(view.version)

    return build_success_response(present_property_sector_managers(view))


def _with_etag(
    response: Response, view: PropertyView, history: tuple[HistoryEntry, ...] | None = None
) -> SuccessResponse:
    """Devolve a propriedade com o `ETag` da versao atual, para o `If-Match` seguinte.

    `history` e so de `getProperty`; sem ele, o campo nao existe (SPEC-012, D10).
    """

    response.headers["ETag"] = format_etag(view.property.version)

    return build_success_response(present_property(view, history))


def _present_lookup_item(prop: Property) -> dict[str, str]:
    """`PropertyLookupItem`: so `id`, `name`, `type` e `status` (SPEC-022)."""

    return {
        "id": prop.property_id,
        "name": prop.data.name,
        "type": prop.data.type.value,
        "status": prop.status.value,
    }
