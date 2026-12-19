"""Rota interna dos responsaveis de uma unidade (SPEC-002), sob o prefixo /api/v1."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_files_structure_queries
from org_api.api.internal_auth import require_internal_consumer
from org_api.application.files_structure_queries import FilesStructureQueries

router = APIRouter(prefix="/api/v1/unit-managers", tags=["Interno"])

QueriesDep = Annotated[FilesStructureQueries, Depends(get_files_structure_queries)]
PropertyIdQuery = Annotated[str, Query(alias="propertyId", min_length=1, max_length=64)]
SectorIdQuery = Annotated[str | None, Query(alias="sectorId", min_length=1, max_length=64)]


@router.get(
    "",
    operation_id="getUnitManagers",
    dependencies=[Depends(require_internal_consumer("getUnitManagers"))],
)
def get_unit_managers(
    property_id: PropertyIdQuery,
    queries: QueriesDep,
    sector_id: SectorIdQuery = None,
) -> SuccessResponse:
    """Responsaveis da unidade, para o aviso do acesso de emergencia (FR-018).

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031).
    """

    return build_success_response(
        {"userIds": list(queries.unit_managers(property_id, sector_id))}
    )
