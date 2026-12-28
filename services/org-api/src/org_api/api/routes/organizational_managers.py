"""Rotas internas do gestor organizacional (SPEC-035, D11; SPEC-038, D2), sob /api/v1."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_organizational_manager_queries
from org_api.api.internal_auth import require_internal_consumer
from org_api.api.schemas.organizational_manager import (
    parse_managed_units_query,
    parse_organizational_manager_query,
    present_managed_units,
    present_organizational_manager,
)
from org_api.application.organizational_manager_queries import (
    OrganizationalManagerQueries,
)

router = APIRouter(prefix="/api/v1/organizational-managers", tags=["Interno"])

QueriesDep = Annotated[
    OrganizationalManagerQueries, Depends(get_organizational_manager_queries)
]


@router.get(
    "/resolve",
    operation_id="resolveOrganizationalManager",
    dependencies=[Depends(require_internal_consumer("resolveOrganizationalManager"))],
)
def resolve_organizational_manager(request: Request, queries: QueriesDep) -> SuccessResponse:
    """Gestor organizacional da propriedade, para o Servico de Gerenciamento de Tarefas.

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031),
    conferido antes da validacao dos parametros. Inexistente ou inativa da 200 com nulos.
    """

    query = parse_organizational_manager_query(request)
    manager = queries.resolve(query.propertyId, query.sectorId, query.userId)

    return build_success_response(present_organizational_manager(manager))


@router.get(
    "/managed-units",
    operation_id="getOrganizationalManagerUnits",
    dependencies=[Depends(require_internal_consumer("getOrganizationalManagerUnits"))],
)
def get_organizational_manager_units(request: Request, queries: QueriesDep) -> SuccessResponse:
    """Unidades de que a pessoa e gestor, para o Painel da equipe (SPEC-038, ADR-061).

    Sem permissao de usuario: o chamador e autenticado pelo token de servico (ADR-031),
    conferido antes da validacao dos parametros. Quem nao e gestor recebe as listas vazias.
    """

    query = parse_managed_units_query(request)

    return build_success_response(present_managed_units(queries.managed_people(query.userId)))
