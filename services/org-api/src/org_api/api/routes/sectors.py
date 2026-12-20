"""Rotas HTTP de setores (FEAT-ORG-003), sob o prefixo /api/v1 do ADR-012.

Detalhe, edicao, inativacao e reativacao devolvem o `ETag` da versao do setor, e a
edicao, a inativacao e a reativacao exigem essa versao em `If-Match` (ADR-017).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.completed_operation import (
    CompletedOperationResponse,
    build_completed_operation_response,
)
from org_api.api.dependencies import (
    get_correlation_id,
    get_history_service,
    get_principal,
    get_sector_job_title_service,
    get_sector_property_management_service,
    get_sector_service,
)
from org_api.api.etag import format_etag, parse_if_match
from org_api.api.history_presenters import present_history_page
from org_api.api.job_title_presenters import present_sector_job_titles
from org_api.api.operation_impact_presenters import present_operation_impact
from org_api.api.schemas.history import HistoryListQuery, parse_history_query
from org_api.api.schemas.listing import SortOrder
from org_api.api.schemas.operation_impact import (
    InactivationImpactQuery,
    JobTitlesRemovalImpactQuery,
    parse_repeated_query,
)
from org_api.api.schemas.sector import (
    SectorFormOptionsQuery,
    SectorInput,
    SectorListQuery,
    SectorPresenceRankingQuery,
    SectorPropertyManagementQuery,
    SectorReportQuery,
    SectorUpdateInput,
)
from org_api.api.schemas.sector_job_titles import SectorJobTitlesInput
from org_api.api.sector_presenters import (
    present_presence_ranking,
    present_sector,
    present_sector_form_options,
    present_sector_list,
    present_sector_units,
)
from org_api.application.history_service import HistoryService
from org_api.application.sector_job_title_service import (
    SectorJobTitleService,
    SectorJobTitlesView,
)
from org_api.application.sector_property_management_service import (
    SectorPropertyManagementService,
)
from org_api.application.sector_service import SectorService, SectorView
from org_api.domain.csv_report import CSV_MEDIA_TYPE
from org_api.domain.permissions import Principal

router = APIRouter(prefix="/api/v1/sectors", tags=["Setores"])

ServiceDep = Annotated[SectorService, Depends(get_sector_service)]
JobTitlesServiceDep = Annotated[SectorJobTitleService, Depends(get_sector_job_title_service)]
HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]
ManagementServiceDep = Annotated[
    SectorPropertyManagementService, Depends(get_sector_property_management_service)
]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]
IfMatchDep = Annotated[str | None, Header(alias="If-Match")]


@router.get("", operation_id="listSectors")
def list_sectors(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    query = SectorListQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal,
        page=query.page,
        page_size=query.pageSize,
        status=query.status,
        search=query.search,
        presence=query.presence,
        sector_type=query.type,
        sort_by=query.sortBy,
        descending=query.sortOrder is SortOrder.DESC,
    )

    return build_success_response(present_sector_list(result))


@router.get("/report", operation_id="exportSectorsReport")
def export_sectors_report(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> Response:
    """Devolve o CSV; precisa ficar antes de `/{sector_id}` para nao ser tomada como id."""

    query = SectorReportQuery.model_validate(dict(request.query_params))
    content = service.export_report(
        principal,
        correlation_id=correlation_id,
        status=query.status,
        search=query.search,
        presence=query.presence,
        sector_type=query.type,
    )
    filename = f"relatorio-setores-{datetime.now(UTC).date().isoformat()}.csv"

    return Response(
        content=content,
        media_type=CSV_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# Declarada antes de /{sector_id}, para "presence-ranking" nao ser lido como identificador.
@router.get("/presence-ranking", operation_id="getSectorPresenceRanking")
def get_sector_presence_ranking(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Ranking de presenca dos setores ativos (TASK-ORG-026)."""

    query = SectorPresenceRankingQuery.model_validate(dict(request.query_params))
    result = service.presence_ranking(principal, metric=query.metric, limit=query.limit)

    return build_success_response(present_presence_ranking(result))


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
        correlation_id=correlation_id,
    )

    return build_success_response(present_sector(view))


# Declarada antes de /{sector_id}, para "form-options" nao ser lido como identificador.
@router.get("/form-options", operation_id="getSectorFormOptions")
def get_sector_form_options(
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    SectorFormOptionsQuery.model_validate(dict(request.query_params))

    return build_success_response(present_sector_form_options(service.form_options(principal)))


@router.get("/{sector_id}", operation_id="getSector")
def get_sector(
    sector_id: str,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return _with_etag(response, service.get(principal, sector_id))


@router.put("/{sector_id}", operation_id="updateSector")
def update_sector(
    sector_id: str,
    body: SectorUpdateInput,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    view = service.update(
        principal,
        sector_id,
        name=body.name,
        sector_type=body.type,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    return _with_etag(response, view)


@router.post("/{sector_id}/inactivate", operation_id="inactivateSector")
def inactivate_sector(
    sector_id: str,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> CompletedOperationResponse:
    view = service.inactivate(
        principal,
        sector_id,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    response.headers["ETag"] = format_etag(view.sector.version)

    return build_completed_operation_response(
        present_sector(view), view.cancelled_invitations_count
    )


@router.get("/{sector_id}/inactivation-impact", operation_id="getSectorInactivationImpact")
def get_sector_inactivation_impact(
    sector_id: str,
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Consulta previa de `inactivateSector`, so leitura (SPEC-010, FR-017)."""

    parse_repeated_query(InactivationImpactQuery, request)
    impact = service.preview_inactivation(principal, sector_id)

    return build_success_response(present_operation_impact(impact))


@router.post("/{sector_id}/activate", operation_id="activateSector")
def activate_sector(
    sector_id: str,
    response: Response,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> SuccessResponse:
    """Reativa o setor inativo, sem restaurar vinculos (TASK-ORG-023)."""

    view = service.activate(
        principal,
        sector_id,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    return _with_etag(response, view)


@router.get("/{sector_id}/history", operation_id="listSectorHistory")
def list_sector_history(
    sector_id: str,
    request: Request,
    service: HistoryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Historico do setor, do mais novo para o mais antigo (SPEC-012)."""

    query = parse_history_query(HistoryListQuery, request)
    result = service.list_sector(
        principal, sector_id, query.to_domain(), page=query.page, page_size=query.pageSize
    )

    return build_success_response(present_history_page(result))


@router.get("/{sector_id}/property-management", operation_id="listSectorPropertyManagement")
def list_sector_property_management(
    sector_id: str,
    request: Request,
    service: ManagementServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """"Gestao por unidade" do detalhe do setor (SPEC-011)."""

    query = SectorPropertyManagementQuery.model_validate(dict(request.query_params))
    result = service.list(
        principal,
        sector_id,
        page=query.page,
        page_size=query.pageSize,
        status=query.status,
        search=query.search,
        region=query.region,
    )

    return build_success_response(present_sector_units(result))


@router.get("/{sector_id}/job-titles", operation_id="getSectorJobTitles")
def get_sector_job_titles(
    sector_id: str,
    response: Response,
    service: JobTitlesServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    return _with_job_titles_etag(response, service.get(principal, sector_id))


@router.put("/{sector_id}/job-titles", operation_id="replaceSectorJobTitles")
def replace_sector_job_titles(
    sector_id: str,
    body: SectorJobTitlesInput,
    response: Response,
    service: JobTitlesServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
    if_match: IfMatchDep = None,
) -> CompletedOperationResponse:
    view = service.replace(
        principal,
        sector_id,
        body.jobTitleIds,
        expected_version=parse_if_match(if_match),
        correlation_id=correlation_id,
    )

    response.headers["ETag"] = format_etag(view.version)

    return build_completed_operation_response(
        present_sector_job_titles(view), view.cancelled_invitations_count
    )


@router.get(
    "/{sector_id}/job-titles/removal-impact", operation_id="getSectorJobTitlesRemovalImpact"
)
def get_sector_job_titles_removal_impact(
    sector_id: str,
    request: Request,
    service: JobTitlesServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Consulta previa da retirada em `replaceSectorJobTitles`, so leitura (SPEC-010, FR-017)."""

    query = parse_repeated_query(JobTitlesRemovalImpactQuery, request)
    impact = service.preview_removal(principal, sector_id, query.jobTitleId)

    return build_success_response(present_operation_impact(impact))


def _with_job_titles_etag(response: Response, view: SectorJobTitlesView) -> SuccessResponse:
    """O `ETag` e a versao da lista de cargos, separada da versao do setor (ADR-017)."""

    response.headers["ETag"] = format_etag(view.version)

    return build_success_response(present_sector_job_titles(view))


def _with_etag(response: Response, view: SectorView) -> SuccessResponse:
    response.headers["ETag"] = format_etag(view.sector.version)

    return build_success_response(present_sector(view))
