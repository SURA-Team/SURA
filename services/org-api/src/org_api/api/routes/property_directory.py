"""Rota interna da lista de propriedades e setores (SPEC-002), sob o prefixo /api/v1."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_files_structure_queries
from org_api.api.internal_auth import require_internal_consumer
from org_api.application.files_structure_queries import FilesStructureQueries

router = APIRouter(prefix="/api/v1/properties", tags=["Interno"])

QueriesDep = Annotated[FilesStructureQueries, Depends(get_files_structure_queries)]


@router.get(
    "/directory",
    operation_id="listPropertyDirectory",
    dependencies=[Depends(require_internal_consumer("listPropertyDirectory"))],
)
def list_property_directory(queries: QueriesDep) -> SuccessResponse:
    """Propriedades ativas com os setores ativos, para o Servico de Arquivos (ADR-054).

    Incluida antes das rotas de `/{property_id}`, que tambem casariam com o caminho.
    """

    return build_success_response(
        {
            "items": [
                {
                    "id": item.prop.property_id,
                    "name": item.prop.data.name,
                    "type": item.prop.data.type.value,
                    "sectors": [
                        {"id": sector.sector_id, "name": sector.name} for sector in item.sectors
                    ],
                }
                for item in queries.property_directory()
            ]
        }
    )
