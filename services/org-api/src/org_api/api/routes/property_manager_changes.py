"""Rotas internas `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`
(SPEC-013, T056; ADR-040), consumidas so pelo Servico de Usuarios.

Nao exigem credencial de usuario: o Servico de Usuarios ja verificou a permissao da
transferencia ou da inativacao (ADR-040, decisao 5). O servico chamador e autenticado
pelo token de servico do ADR-031 (`internal_auth`).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path
from sura_common.responses import SuccessResponse, build_success_response

from org_api.api.dependencies import get_correlation_id, get_user_manager_change_service
from org_api.api.internal_auth import require_internal_consumer
from org_api.api.schemas.property_manager_changes import UserPropertyManagerChangeInput
from org_api.application.user_manager_change_service import UserManagerChangeService

router = APIRouter(prefix="/api/v1/property-managers/user-changes", tags=["Interno"])

ServiceDep = Annotated[UserManagerChangeService, Depends(get_user_manager_change_service)]
CorrelationDep = Annotated[str, Depends(get_correlation_id)]


@router.post(
    "/check",
    operation_id="checkUserPropertyManagerChange",
    dependencies=[Depends(require_internal_consumer("checkUserPropertyManagerChange"))],
)
def check_user_property_manager_change(
    body: UserPropertyManagerChangeInput,
    service: ServiceDep,
) -> SuccessResponse:
    """Efeito calculado, sem gravar nada (research D6)."""

    return build_success_response(service.check(body.to_domain()).to_dict())


@router.put(
    "/{operation_id}",
    operation_id="applyUserPropertyManagerChange",
    dependencies=[Depends(require_internal_consumer("applyUserPropertyManagerChange"))],
)
def apply_user_property_manager_change(
    operation_id: Annotated[str, Path(min_length=1, max_length=64)],
    body: UserPropertyManagerChangeInput,
    service: ServiceDep,
    correlation_id: CorrelationDep,
) -> SuccessResponse:
    """Aplica o efeito numa transacao, idempotente pela chave da operacao (research D5)."""

    result = service.apply(operation_id, body.to_domain(), correlation_id=correlation_id)

    return build_success_response(result.to_dict())
