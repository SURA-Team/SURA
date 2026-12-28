"""Rotas HTTP do catalogo de cargos (TASK-ORG-004), sob o prefixo /api/v1 do ADR-012."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.completed_operation import (
    CompletedOperationResponse,
    build_completed_operation_response,
)
from org_api.api.dependencies import (
    get_correlation_id,
    get_history_service,
    get_job_title_service,
    get_principal,
    get_structure_lookup_queries,
)
from org_api.api.history_presenters import present_history_page
from org_api.api.internal_auth import require_internal_consumer
from org_api.api.job_title_presenters import (
    present_job_title,
    present_job_title_ancestors,
    present_job_title_detail,
    present_job_title_list,
)
from org_api.api.operation_impact_presenters import present_operation_impact
from org_api.api.schemas.history import HistoryListQuery, parse_history_query
from org_api.api.schemas.job_title import (
    JobTitleInput,
    JobTitleListQuery,
    JobTitleParentInput,
)
from org_api.api.schemas.listing import SortOrder
from org_api.api.schemas.operation_impact import (
    InactivationImpactQuery,
    parse_repeated_query,
)
from org_api.api.schemas.structure_lookup import parse_lookup_ids
from org_api.application.history_service import HistoryService
from org_api.application.job_title_service import JobTitleService
from org_api.application.structure_lookup_queries import StructureLookupQueries
from org_api.domain.job_title import JobTitle
from org_api.domain.permissions import Principal
from org_api.domain.sector import SectorType

router = APIRouter(prefix="/api/v1/job-titles", tags=["Cargos"])

ServiceDep = Annotated[JobTitleService, Depends(get_job_title_service)]
HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]
LookupQueriesDep = Annotated[StructureLookupQueries, Depends(get_structure_lookup_queries)]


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
        sector_type=SectorType(query.sectorType.value) if query.sectorType else None,
        descendant_of=query.descendantOf,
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


@router.get(
    "/lookup",
    operation_id="lookupJobTitlesByIds",
    tags=["Interno"],
    dependencies=[Depends(require_internal_consumer("lookupJobTitlesByIds"))],
)
def lookup_job_titles_by_ids(request: Request, queries: LookupQueriesDep) -> SuccessResponse:
    """Cargos por identificador, em qualquer situacao, para o Servico de Chat.

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031),
    conferido antes da validacao dos `id`. Declarada antes de `/{job_title_id}` (SPEC-022).
    """

    job_titles = queries.lookup_job_titles(parse_lookup_ids(request))

    return build_success_response({"items": [_present_lookup_item(jt) for jt in job_titles]})


@router.get("/{job_title_id}", operation_id="getJobTitle")
def get_job_title(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    detail = service.get_detail(principal, job_title_id)

    return build_success_response(present_job_title_detail(detail))


@router.get("/{job_title_id}/ancestors", operation_id="getJobTitleAncestors", tags=["Interno"])
def get_job_title_ancestors(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Cargos superiores, do imediato ao topo; consumo interno do Servico de Usuarios."""

    ancestors = service.ancestors(principal, job_title_id)

    return build_success_response(present_job_title_ancestors(job_title_id, ancestors))


@router.get("/{job_title_id}/history", operation_id="listJobTitleHistory")
def list_job_title_history(
    job_title_id: str,
    request: Request,
    service: HistoryServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Historico do cargo, do mais novo para o mais antigo (SPEC-012)."""

    query = parse_history_query(HistoryListQuery, request)
    result = service.list_job_title(
        principal, job_title_id, query.to_domain(), page=query.page, page_size=query.pageSize
    )

    return build_success_response(present_history_page(result))


@router.put("/{job_title_id}", operation_id="updateJobTitle")
def update_job_title(
    job_title_id: str,
    body: JobTitleInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    job_title = service.update(
        principal,
        job_title_id,
        body.to_domain(),
        correlation_id=correlation_id,
    )

    return build_success_response(present_job_title(job_title))


@router.put("/{job_title_id}/parent", operation_id="updateJobTitleParent")
def update_job_title_parent(
    job_title_id: str,
    body: JobTitleParentInput,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    """Define o cargo superior na arvore de cargos (ADR-030); so altera o superior."""

    job_title = service.update_parent(
        principal,
        job_title_id,
        body.parentJobTitleId,
        correlation_id=correlation_id,
    )

    return build_success_response(present_job_title(job_title))


@router.delete(
    "/{job_title_id}",
    operation_id="deleteJobTitle",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_job_title(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> Response:
    service.delete(principal, job_title_id, correlation_id=correlation_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{job_title_id}/activate", operation_id="activateJobTitle")
def activate_job_title(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    job_title = service.activate(principal, job_title_id, correlation_id=correlation_id)

    return build_success_response(present_job_title(job_title))


@router.post("/{job_title_id}/inactivate", operation_id="inactivateJobTitle")
def inactivate_job_title(
    job_title_id: str,
    service: ServiceDep,
    principal: PrincipalDep,
    correlation_id: CorrelationDep,
) -> CompletedOperationResponse:
    result = service.inactivate(principal, job_title_id, correlation_id=correlation_id)

    return build_completed_operation_response(
        present_job_title(result.job_title), result.cancelled_invitations_count
    )


@router.get("/{job_title_id}/inactivation-impact", operation_id="getJobTitleInactivationImpact")
def get_job_title_inactivation_impact(
    job_title_id: str,
    request: Request,
    service: ServiceDep,
    principal: PrincipalDep,
) -> SuccessResponse:
    """Consulta previa de `inactivateJobTitle`, so leitura (SPEC-010, FR-017)."""

    parse_repeated_query(InactivationImpactQuery, request)
    impact = service.preview_inactivation(principal, job_title_id)

    return build_success_response(present_operation_impact(impact))


def _present_lookup_item(job_title: JobTitle) -> dict[str, str]:
    """`JobTitleLookupItem`: so `id`, `name` e `status` (SPEC-022)."""

    return {
        "id": job_title.job_title_id,
        "name": job_title.name,
        "status": job_title.status.value,
    }
