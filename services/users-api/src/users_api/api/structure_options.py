"""Rotas das opcoes de propriedade, setor e cargo (SPEC-019), sob o prefixo /api/v1/users.

`getUserFilterOptions`, `getInvitationOptions` e `getUserTransferOptions`. Registradas antes
de `GET /users/{id}` em `main.py`, para `{id}` nao capturar `filter-options` nem
`invitation-options`. Nenhuma aceita parametro de consulta (400, ADR-011); Estrutura
Organizacional fora do ar responde 503 `SERVICE_UNAVAILABLE`, pelo tratamento ja registrado
para `StructureUnavailableError`.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Request
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_active_structure,
    get_correlation_id,
    get_job_title_hierarchy,
    get_official_link_repository,
    get_principal,
    get_structure_directory,
)
from users_api.api.routes import _validate_query
from users_api.api.schemas import NoQuery
from users_api.api.transfer import get_transfer_repository
from users_api.application.ports.active_structure import ActiveStructureReader
from users_api.application.ports.invitation import StructureDirectory
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.structure_options_queries import (
    StructureOptionsQueries,
    TransferOptions,
)
from users_api.domain.invitation import NamedRef, OfficialLinkNames
from users_api.domain.permissions import Principal
from users_api.domain.structure_options import StructureOptions

structure_options_router = APIRouter(prefix="/api/v1/users", tags=["Usuários"])


def get_structure_options_queries(
    structure: Annotated[ActiveStructureReader, Depends(get_active_structure)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
    transfers: Annotated[TransferRepository, Depends(get_transfer_repository)],
    hierarchy: Annotated[JobTitleHierarchy, Depends(get_job_title_hierarchy)],
    names: Annotated[StructureDirectory, Depends(get_structure_directory)],
) -> StructureOptionsQueries:
    return StructureOptionsQueries(structure, links, transfers, hierarchy, names)


QueriesDep = Annotated[StructureOptionsQueries, Depends(get_structure_options_queries)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]


def _named(ref: NamedRef) -> dict[str, str]:
    return {"id": ref.id, "name": ref.name}


def present_structure_options(options: StructureOptions) -> dict[str, Any]:
    """`StructureOptions` do contrato de Usuarios."""

    return {
        "fixed": {
            "propertyId": options.fixed_property_id,
            "sectorId": options.fixed_sector_id,
        },
        "properties": [
            {
                "id": prop.id,
                "name": prop.name,
                "sectors": [
                    {
                        "id": sector.id,
                        "name": sector.name,
                        "jobTitles": [
                            {"id": job_title.id, "name": job_title.name}
                            for job_title in sector.job_titles
                        ],
                    }
                    for sector in prop.sectors
                ],
            }
            for prop in options.properties
        ],
    }


def _present_link(link: OfficialLinkNames | None) -> dict[str, Any] | None:
    if link is None:
        return None
    return {
        "property": _named(link.property),
        "sector": _named(link.sector),
        "jobTitle": _named(link.job_title),
    }


def present_transfer_options(result: TransferOptions) -> dict[str, Any]:
    """`TransferOptions` do contrato de Usuarios: `currentLink` e as opcoes."""

    return {"currentLink": _present_link(result.current_link)} | present_structure_options(
        result.options
    )


@structure_options_router.get("/filter-options", operation_id="getUserFilterOptions")
def get_user_filter_options(
    request: Request,
    principal: PrincipalDep,
    queries: QueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Opcoes do filtro da lista de usuarios, no alcance de `users.users.read` (FR-006)."""

    _validate_query(NoQuery, request)

    return build_success_response(
        present_structure_options(queries.filter_options(principal, correlation_id))
    )


@structure_options_router.get("/invitation-options", operation_id="getInvitationOptions")
def get_invitation_options(
    request: Request,
    principal: PrincipalDep,
    queries: QueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Opcoes do convite, no alcance de `users.invitations.create` (FR-004)."""

    _validate_query(NoQuery, request)

    return build_success_response(
        present_structure_options(queries.invitation_options(principal, correlation_id))
    )


@structure_options_router.get("/{id}/transfer-options", operation_id="getUserTransferOptions")
def get_user_transfer_options(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    queries: QueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Destinos da transferencia e o vinculo atual, depois das recusas de `transferUser`."""

    _validate_query(NoQuery, request)
    result = queries.transfer_options(principal, user_id, access_token, correlation_id)

    return build_success_response(present_transfer_options(result))
