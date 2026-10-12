"""Consultas internas da Auth API, sob o prefixo /api/v1 do ADR-012.

Sem credencial: a autenticacao entre servicos depende de ADR proprio, ainda nao
criado, e as rotas nao podem ser expostas fora do ambiente local ate la.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import get_identity_queries
from users_api.api.schemas import IdentityByEmailQuery, NoQuery
from users_api.application.identity_queries import IdentityQueries
from users_api.domain.user import UserIdentity

router = APIRouter(prefix="/api/v1/users", tags=["Interno"])

QueriesDep = Annotated[IdentityQueries, Depends(get_identity_queries)]


@router.get("/identity", operation_id="findUserIdentityByEmail")
def find_user_identity_by_email(request: Request, queries: QueriesDep) -> SuccessResponse:
    query = IdentityByEmailQuery.model_validate(dict(request.query_params))

    return build_success_response(_present(queries.find_by_email(query.email)))


@router.get("/{id}/identity", operation_id="getUserIdentity")
def get_user_identity(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    queries: QueriesDep,
) -> SuccessResponse:
    NoQuery.model_validate(dict(request.query_params))

    return build_success_response(_present(queries.get_by_id(user_id)))


def _present(identity: UserIdentity) -> dict[str, str]:
    """Somente os campos do `UserIdentity` do contrato."""

    return {"id": identity.user_id, "email": identity.email, "status": identity.status.value}
