"""Rota interna da estrutura ativa (`getActiveStructureTree`, SPEC-019, T009).

So o Servico de Usuarios a chama (ADR-031), para montar as opcoes de propriedade, setor e
cargo do filtro, do convite e da transferencia numa unica chamada (FR-010; ADR-001). O
gateway nunca a expoe.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request
from fastapi.exceptions import RequestValidationError
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_active_structure_tree_queries
from org_api.api.internal_auth import require_internal_consumer
from org_api.application.active_structure_tree_queries import (
    ActiveStructureTree,
    ActiveStructureTreeQueries,
)

router = APIRouter(prefix="/api/v1", tags=["Interno"])

QueriesDep = Annotated[ActiveStructureTreeQueries, Depends(get_active_structure_tree_queries)]


def _reject_any_query_param(request: Request) -> None:
    """A operacao nao aceita parametros: qualquer um e recusado com 400 (ADR-011)."""

    names = list(dict.fromkeys(name for name, _ in request.query_params.multi_items()))
    if names:
        raise RequestValidationError(
            [
                {"type": "extra_forbidden", "loc": ("query", name), "msg": "", "input": None}
                for name in names
            ]
        )


def present_active_structure_tree(tree: ActiveStructureTree) -> dict[str, Any]:
    """`ActiveStructureTree` do contrato de Estrutura Organizacional."""

    return {
        "properties": [
            {"id": item.id, "name": item.name, "type": item.type.value}
            for item in tree.properties
        ],
        "propertyTypeSectors": [
            {"type": item.type.value, "sectorIds": list(item.sector_ids)}
            for item in tree.property_type_sectors
        ],
        "sectors": [
            {"id": item.id, "name": item.name, "jobTitleIds": list(item.job_title_ids)}
            for item in tree.sectors
        ],
        "jobTitles": [
            {"id": item.id, "name": item.name, "parentJobTitleId": item.parent_job_title_id}
            for item in tree.job_titles
        ],
    }


@router.get(
    "/structure-tree",
    operation_id="getActiveStructureTree",
    dependencies=[Depends(require_internal_consumer("getActiveStructureTree"))],
)
def get_active_structure_tree(request: Request, queries: QueriesDep) -> SuccessResponse:
    """Estrutura ativa inteira, sem paginacao; token de servico conferido antes dos parametros."""

    _reject_any_query_param(request)

    return build_success_response(present_active_structure_tree(queries.get()))
