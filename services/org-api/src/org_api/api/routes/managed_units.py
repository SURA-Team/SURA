"""Rota interna das responsabilidades de uma pessoa (SPEC-002), sob o prefixo /api/v1."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_files_structure_queries
from org_api.api.internal_auth import require_internal_consumer
from org_api.application.files_structure_queries import FilesStructureQueries

router = APIRouter(prefix="/api/v1/managed-units", tags=["Interno"])

QueriesDep = Annotated[FilesStructureQueries, Depends(get_files_structure_queries)]
UserIdPath = Annotated[str, Path(alias="userId", min_length=1, max_length=64)]


@router.get(
    "/{userId}",
    operation_id="getUserManagedUnits",
    dependencies=[Depends(require_internal_consumer("getUserManagedUnits"))],
)
def get_user_managed_units(user_id: UserIdPath, queries: QueriesDep) -> SuccessResponse:
    """Unidades de que a pessoa e responsavel, para o Servico de Arquivos (ADR-054).

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031).
    """

    units = queries.managed_units(user_id)

    return build_success_response(
        {
            "userId": user_id,
            "properties": [{"propertyId": property_id} for property_id in units.property_ids],
            "propertySectors": [
                {"propertyId": property_id, "sectorId": sector_id}
                for property_id, sector_id in units.property_sectors
            ],
        }
    )
