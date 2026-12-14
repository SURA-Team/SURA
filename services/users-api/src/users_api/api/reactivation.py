"""`reactivateUser` (`POST /api/v1/users/{id}/reactivate`, SPEC-016, ADR-056).

Num modulo proprio, como a transferencia. A resposta nao traz e-mail, CPF, telefone nem
endereco: o cliente os consulta em `getUser`, com a regra do ADR-055.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Header, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_correlation_id,
    get_principal,
    get_user_reactivation_service,
)
from users_api.api.routes import _utc, _validate_query
from users_api.api.schemas import NoQuery, ReactivationInput
from users_api.application.user_reactivation_service import (
    UserReactivationService,
    require_reactivation,
)
from users_api.domain.permissions import Principal
from users_api.domain.reactivation import ReactivatedUser, ReactivationRequest
from users_api.domain.user_query import OfficialLinkIds

reactivation_router = APIRouter(prefix="/api/v1/users", tags=["Usuários"])


def get_reactivation_principal(
    principal: Annotated[Principal, Depends(get_principal)],
) -> Principal:
    """O 403 vem antes da validacao da chave e do corpo (research D2): as dependencias
    rodam antes de o FastAPI responder os erros de validacao."""

    require_reactivation(principal)

    return principal


@reactivation_router.post("/{id}/reactivate", operation_id="reactivateUser")
def reactivate_user(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    idempotency_key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=1, max_length=255)
    ],
    body: Annotated[ReactivationInput, Body()],
    principal: Annotated[Principal, Depends(get_reactivation_principal)],
    access_token: Annotated[str, Depends(get_access_token)],
    service: Annotated[UserReactivationService, Depends(get_user_reactivation_service)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> SuccessResponse:
    """Devolve o acesso ao usuario inativo, com novo vinculo oficial. So responde depois da
    senha temporaria e do e-mail da reativacao, enviados pela Auth API."""

    _validate_query(NoQuery, request)
    user = service.reactivate(
        principal,
        ReactivationRequest(
            user_id=user_id,
            idempotency_key=idempotency_key,
            link=OfficialLinkIds(
                body.officialLink.propertyId,
                body.officialLink.sectorId,
                body.officialLink.jobTitleId,
            ),
        ),
        access_token,
        correlation_id,
    )

    return build_success_response(_present_reactivated(user))


def _present_reactivated(user: ReactivatedUser) -> dict[str, Any]:
    """`ReactivatedUser` do contrato; `name` omitido sem o autocadastro concluido."""

    item: dict[str, Any] = {"id": user.user_id}
    if user.name is not None:
        item["name"] = user.name

    return item | {
        "status": user.status.value,
        "officialLink": {
            "property": {"id": user.link.property.id, "name": user.link.property.name},
            "sector": {"id": user.link.sector.id, "name": user.link.sector.name},
            "jobTitle": {"id": user.link.job_title.id, "name": user.link.job_title.name},
        },
        "reactivatedAt": _utc(user.reactivated_at),
    }
