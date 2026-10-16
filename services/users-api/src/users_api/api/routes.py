"""Consultas internas do Servico de Usuarios, sob o prefixo /api/v1 do ADR-012.

As consultas de identidade da Auth API nao tem credencial: a autenticacao entre
servicos depende de ADR proprio, ainda nao criado, e as rotas nao podem ser expostas
fora do ambiente local ate la. As de vinculos, consumidas por Estrutura
Organizacional, exigem o Bearer de quem chama e a permissao `users.links.read`.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_identity_queries,
    get_principal,
    get_user_link_queries,
)
from users_api.api.schemas import (
    IdentityByEmailQuery,
    NoQuery,
    UserLinkCountsQuery,
    UserLinksQuery,
)
from users_api.application.identity_queries import IdentityQueries
from users_api.application.user_link_queries import UserLinkQueries
from users_api.domain.permissions import Principal
from users_api.domain.user import UserIdentity, UserLink

router = APIRouter(prefix="/api/v1/users", tags=["Interno"])

QueriesDep = Annotated[IdentityQueries, Depends(get_identity_queries)]
LinkQueriesDep = Annotated[UserLinkQueries, Depends(get_user_link_queries)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]


@router.get("/identity", operation_id="findUserIdentityByEmail")
def find_user_identity_by_email(request: Request, queries: QueriesDep) -> SuccessResponse:
    query = IdentityByEmailQuery.model_validate(dict(request.query_params))

    return build_success_response(_present(queries.find_by_email(query.email)))


@router.get("/links", operation_id="listPropertyUserLinks")
def list_property_user_links(
    request: Request,
    principal: PrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    query = UserLinksQuery.model_validate(_single_valued(request))
    result = queries.list_links(principal, query.propertyId, query.page, query.pageSize)

    return build_success_response(
        {
            "items": [_present_link(link) for link in result.items],
            "pagination": {
                "page": result.page,
                "pageSize": result.page_size,
                "totalItems": result.total_items,
                "totalPages": result.total_pages,
            },
        }
    )


@router.get("/link-counts", operation_id="countPropertyUserLinks")
def count_property_user_links(
    request: Request,
    principal: PrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    params = {name: request.query_params.getlist(name) for name in request.query_params}
    query = UserLinkCountsQuery.model_validate(params)
    counts = queries.count_links(principal, query.propertyId)

    return build_success_response(
        {
            "items": [
                {"propertyId": property_id, "collaboratorsCount": count}
                for property_id, count in counts.items()
            ]
        }
    )


@router.get("/{id}/identity", operation_id="getUserIdentity")
def get_user_identity(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    queries: QueriesDep,
) -> SuccessResponse:
    NoQuery.model_validate(dict(request.query_params))

    return build_success_response(_present(queries.get_by_id(user_id)))


def _single_valued(request: Request) -> dict[str, str | list[str]]:
    """Parametro repetido vira lista, que o modelo escalar recusa com 400 (ADR-011)."""

    params: dict[str, str | list[str]] = {}
    for name in request.query_params:
        values = request.query_params.getlist(name)
        params[name] = values[0] if len(values) == 1 else values

    return params


def _present(identity: UserIdentity) -> dict[str, str]:
    """Somente os campos do `UserIdentity` do contrato."""

    return {"id": identity.user_id, "email": identity.email, "status": identity.status.value}


def _present_link(link: UserLink) -> dict[str, Any]:
    """`UserLink` do contrato; sem `name` enquanto o autocadastro nao e concluido."""

    item: dict[str, Any] = {"id": link.user_id}
    if link.name is not None:
        item["name"] = link.name

    return item | {"email": link.email, "sectorId": link.sector_id, "jobTitleId": link.job_title_id}
