"""Operacoes internas do Servico de Usuarios, sob o prefixo /api/v1 do ADR-012.

As consultas de identidade da Auth API e as da autorizacao e do catalogo de permissoes nao
tem credencial: a autenticacao entre servicos depende de ADR proprio, ainda nao criado, e
as rotas nao podem ser expostas fora do ambiente local ate la. Por isso, a recusa de
consumidor nao previsto no contrato ainda nao e aplicada (TASK-USER-004). A busca de
candidatos a responsavel de propriedade, de Estrutura Organizacional, tambem nao tem
credencial (TASK-USER-011), nem a consulta de usuarios por identificador (`lookupUsersByIds`,
SPEC-013). As de vinculos,
consumidas por Estrutura Organizacional (contagens por propriedade e por setor e cargos por
propriedade, TASK-USER-003 e TASK-USER-012), exigem o Bearer de quem chama e a permissao
`users.links.read`; a inativacao exige `users.users.inactivate` (TASK-USER-002), e o
detalhe e a listagem de usuarios, `users.users.read` (TASK-USER-006). As de perfis e do
catalogo, consumidas pelo aplicativo, exigem `users.roles.read` e, para substituir as
permissoes do perfil, `users.roles.update` (TASK-USER-015).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Path, Request, Response, status
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ValidationError
from sura_common.responses import SuccessResponse, build_success_response

from users_api.api.dependencies import (
    get_access_token,
    get_address_lookup_service,
    get_authorization_queries,
    get_chat_directory_queries,
    get_correlation_id,
    get_identity_queries,
    get_invitation_batch_cancellation_service,
    get_invitation_service,
    get_job_title_link_count_queries,
    get_job_title_roles_service,
    get_official_link_queries,
    get_permission_catalog_service,
    get_principal,
    get_property_manager_candidate_queries,
    get_property_user_preview_queries,
    get_role_service,
    get_user_inactivation_service,
    get_user_link_queries,
    get_user_lookup_queries,
    get_user_queries,
    get_user_roles_service,
)
from users_api.api.internal_auth import (
    get_internal_principal,
    require_internal_consumer,
)
from users_api.api.schemas import (
    DEFAULT_PREVIEW_LIMIT,
    ROLE_CODE_PATTERN,
    SERVICE_PREFIX_PATTERN,
    AddressLookupQuery,
    IdentityByEmailQuery,
    InactivationInput,
    InvitationInput,
    InvitationListQuery,
    JobTitleLinkCountsQuery,
    JobTitleUserPreviewsQuery,
    NoQuery,
    PendingInvitationCancellationInput,
    PermissionCatalogInput,
    PermissionListQuery,
    PrimaryManagerReplacementInput,
    PropertyJobTitlesQuery,
    PropertyManagerCandidatesQuery,
    PropertyUserPreviewsQuery,
    RoleCodesInput,
    RoleInput,
    RoleListQuery,
    RolePermissionsInput,
    RoleUpdateInput,
    SectorLinkCountsQuery,
    StructureLinkCountsQuery,
    UserDirectoryLookupQuery,
    UserDirectoryQuery,
    UserLinkCountsQuery,
    UserLinksQuery,
    UserListQuery,
    UserLookupQuery,
)
from users_api.application.address_lookup_service import AddressLookupService
from users_api.application.authorization_queries import AuthorizationQueries
from users_api.application.chat_directory_queries import ChatDirectoryQueries
from users_api.application.identity_queries import IdentityQueries
from users_api.application.invitation_batch_cancellation import (
    InvitationBatchCancellationService,
)
from users_api.application.invitation_service import InvitationService, InvitedUser
from users_api.application.job_title_link_count_queries import (
    JobTitleLinkCountQueries,
)
from users_api.application.job_title_roles_service import JobTitleRolesService
from users_api.application.official_link_queries import OfficialLinkQueries
from users_api.application.permission_catalog_service import PermissionCatalogService
from users_api.application.property_manager_candidate_queries import (
    PropertyManagerCandidateQueries,
)
from users_api.application.property_user_preview_queries import (
    PropertyUserPreviewQueries,
)
from users_api.application.role_service import RoleService
from users_api.application.user_inactivation_service import UserInactivationService
from users_api.application.user_link_queries import UserLinkQueries
from users_api.application.user_lookup_queries import UserLookupQueries
from users_api.application.user_queries import UserQueries, UserView
from users_api.application.user_roles_service import UserRolesService
from users_api.domain.address import normalize_postal_code
from users_api.domain.authorization import (
    CatalogPermission,
    Grant,
    PermissionDefinition,
    Role,
    UserAuthorization,
)
from users_api.domain.inactivation import InactivatedUser
from users_api.domain.invitation import (
    BatchCancellation,
    CancellationOrigin,
    InvitationRequest,
    Inviter,
)
from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.permissions import Principal
from users_api.domain.personal_data import (
    can_see_full_data,
    mask_cpf,
    mask_email,
    mask_phone,
)
from users_api.domain.property_managers import PrimaryManagerChoice
from users_api.domain.registration import PersonalAddress
from users_api.domain.user import (
    PropertyManagerCandidate,
    UserDirectoryEntry,
    UserIdentity,
    UserLink,
    UserLookupItem,
    UserStatus,
)
from users_api.domain.user_query import (
    INVITATION_STATUSES,
    UserSearch,
    UserSortField,
    statuses_of,
)

router = APIRouter(prefix="/api/v1/users", tags=["Interno"])
catalog_router = APIRouter(prefix="/api/v1/permission-catalogs", tags=["Interno"])
job_title_roles_router = APIRouter(
    prefix="/api/v1/job-title-roles", tags=["Perfis e permissões"]
)
roles_router = APIRouter(prefix="/api/v1/roles", tags=["Perfis e permissões"])
permissions_router = APIRouter(prefix="/api/v1/permissions", tags=["Perfis e permissões"])

QueriesDep = Annotated[IdentityQueries, Depends(get_identity_queries)]
AuthorizationQueriesDep = Annotated[AuthorizationQueries, Depends(get_authorization_queries)]
CatalogServiceDep = Annotated[PermissionCatalogService, Depends(get_permission_catalog_service)]
CorrelationIdDep = Annotated[str, Depends(get_correlation_id)]
JobTitleLinkCountQueriesDep = Annotated[
    JobTitleLinkCountQueries, Depends(get_job_title_link_count_queries)
]
PropertyUserPreviewQueriesDep = Annotated[
    PropertyUserPreviewQueries, Depends(get_property_user_preview_queries)
]
LinkQueriesDep = Annotated[UserLinkQueries, Depends(get_user_link_queries)]
OfficialLinkQueriesDep = Annotated[OfficialLinkQueries, Depends(get_official_link_queries)]
PrincipalDep = Annotated[Principal, Depends(get_principal)]
InternalPrincipalDep = Annotated[Principal, Depends(get_internal_principal)]
InactivationServiceDep = Annotated[
    UserInactivationService, Depends(get_user_inactivation_service)
]
JobTitleRolesServiceDep = Annotated[JobTitleRolesService, Depends(get_job_title_roles_service)]
InvitationServiceDep = Annotated[InvitationService, Depends(get_invitation_service)]
InvitationBatchCancellationDep = Annotated[
    InvitationBatchCancellationService, Depends(get_invitation_batch_cancellation_service)
]
UserQueriesDep = Annotated[UserQueries, Depends(get_user_queries)]
CandidateQueriesDep = Annotated[
    PropertyManagerCandidateQueries, Depends(get_property_manager_candidate_queries)
]
LookupQueriesDep = Annotated[UserLookupQueries, Depends(get_user_lookup_queries)]
AccessTokenDep = Annotated[str, Depends(get_access_token)]
ChatDirectoryQueriesDep = Annotated[ChatDirectoryQueries, Depends(get_chat_directory_queries)]
AddressLookupServiceDep = Annotated[AddressLookupService, Depends(get_address_lookup_service)]
JobTitleIdPath = Annotated[str, Path(alias="jobTitleId", min_length=1, max_length=64)]
RoleServiceDep = Annotated[RoleService, Depends(get_role_service)]
UserRolesServiceDep = Annotated[UserRolesService, Depends(get_user_roles_service)]
RoleCodePath = Annotated[str, Path(alias="code", pattern=ROLE_CODE_PATTERN)]


@roles_router.get("", operation_id="listRoles")
def list_roles(
    request: Request, principal: PrincipalDep, service: RoleServiceDep
) -> SuccessResponse:
    """Perfis cadastrados, inclusive o `admin`, ordenados por `name` (TASK-USER-015)."""

    query = _validate_query(RoleListQuery, request)
    result = service.list_roles(principal, query.page, query.pageSize)

    return build_success_response(
        {
            "items": [_present_role(role) for role in result.items],
            "pagination": {
                "page": result.page,
                "pageSize": result.page_size,
                "totalItems": result.total_items,
                "totalPages": result.total_pages,
            },
        }
    )


# Antes de `/{code}`, para `directory` nao virar codigo de perfil.
@roles_router.get(
    "/directory",
    operation_id="listRoleDirectory",
    tags=["Interno"],
    dependencies=[Depends(require_internal_consumer("listRoleDirectory"))],
)
def list_role_directory(request: Request, service: RoleServiceDep) -> SuccessResponse:
    """Perfis sem o `admin`, pelo nome, so com codigo e nome, para o Servico de Arquivos.

    Interna, com o token de servico do ADR-031 e sem credencial de usuario (SPEC-002, D1
    do plano; ADR-054, item 5). Somente leitura e idempotente.
    """

    _validate_query(NoQuery, request)

    return build_success_response(
        {
            "items": [
                {"code": role.code, "name": role.name} for role in service.list_role_directory()
            ]
        }
    )


@roles_router.get("/{code}", operation_id="getRole")
def get_role(
    request: Request, code: RoleCodePath, principal: PrincipalDep, service: RoleServiceDep
) -> SuccessResponse:
    """O perfil com as permissoes; o `admin` sai com `permissions` vazio (ADR-030)."""

    _validate_query(NoQuery, request)

    return build_success_response(_present_role(service.get_role(principal, code)))


@roles_router.post("", operation_id="createRole", status_code=201)
def create_role(
    request: Request,
    body: Annotated[RoleInput, Body()],
    principal: PrincipalDep,
    service: RoleServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cadastra um perfil sem permissoes; codigo repetido responde 409 (ADR-007, ADR-030)."""

    _validate_query(NoQuery, request)
    role = service.create_role(
        principal, body.code, body.name, body.description, correlation_id
    )

    return build_success_response(_present_role(role))


@roles_router.put("/{code}", operation_id="updateRole")
def update_role(
    request: Request,
    code: RoleCodePath,
    body: Annotated[RoleUpdateInput, Body()],
    principal: PrincipalDep,
    service: RoleServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Substitui nome e descricao do perfil; o codigo nao muda (ADR-013)."""

    _validate_query(NoQuery, request)
    role = service.update_role(principal, code, body.name, body.description, correlation_id)

    return build_success_response(_present_role(role))


@roles_router.delete("/{code}", operation_id="deleteRole", status_code=204)
def delete_role(
    request: Request,
    code: RoleCodePath,
    principal: PrincipalDep,
    service: RoleServiceDep,
    correlation_id: CorrelationIdDep,
) -> Response:
    """Exclui um perfil sem uso; o `admin` e os perfis em uso respondem 409 (ADR-030)."""

    _validate_query(NoQuery, request)
    service.delete_role(principal, code, correlation_id)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@roles_router.put("/{code}/permissions", operation_id="replaceRolePermissions")
def replace_role_permissions(
    request: Request,
    code: RoleCodePath,
    body: Annotated[RolePermissionsInput, Body()],
    principal: PrincipalDep,
    service: RoleServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Substitui a lista completa e so responde depois da invalidacao do cache (ADR-030)."""

    _validate_query(NoQuery, request)
    role = service.replace_permissions(
        principal,
        code,
        [Grant(item.code, item.scope) for item in body.permissions],
        correlation_id,
    )

    return build_success_response(_present_role(role))


@permissions_router.get("", operation_id="listPermissions")
def list_permissions(
    request: Request, principal: PrincipalDep, service: RoleServiceDep
) -> SuccessResponse:
    """Catalogo registrado, ordenado por `code`; sem as descontinuadas por padrao."""

    query = _validate_query(PermissionListQuery, request)
    permissions = service.list_permissions(
        principal, query.service, query.includeDiscontinued == "true"
    )

    return build_success_response({"items": [_present_catalog_permission(p) for p in permissions]})


def _present_role(role: Role) -> dict[str, Any]:
    """`Role` do contrato; `description` so aparece quando o perfil tem uma."""

    item: dict[str, Any] = {
        "code": role.code,
        "name": role.name,
        "protected": role.protected,
        "permissions": [
            {"code": grant.code, "scope": grant.scope.value}
            if grant.scope is not None
            else {"code": grant.code}
            for grant in role.permissions
        ],
    }
    if role.description is not None:
        item["description"] = role.description

    return item


def _present_catalog_permission(permission: CatalogPermission) -> dict[str, Any]:
    """`CatalogPermission` do contrato; `includedInAdmin` so aparece quando e falso."""

    item: dict[str, Any] = {
        "code": permission.code,
        "service": permission.service,
        "description": permission.description,
        "allowedScopes": [scope.value for scope in permission.allowed_scopes],
        "status": "discontinued" if permission.discontinued else "active",
    }
    if not permission.included_in_admin:
        item["includedInAdmin"] = False

    return item


@job_title_roles_router.get("/{jobTitleId}", operation_id="getJobTitleRoles")
def get_job_title_roles(
    request: Request,
    job_title_id: JobTitleIdPath,
    principal: PrincipalDep,
    service: JobTitleRolesServiceDep,
) -> SuccessResponse:
    """Perfis do cargo; cargo sem perfil ou desconhecido devolve lista vazia (ADR-030)."""

    _validate_query(NoQuery, request)
    roles = service.get(principal, job_title_id)

    return build_success_response(_present_job_title_roles(job_title_id, roles))


@job_title_roles_router.put("/{jobTitleId}", operation_id="replaceJobTitleRoles")
def replace_job_title_roles(
    request: Request,
    job_title_id: JobTitleIdPath,
    body: Annotated[RoleCodesInput, Body()],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: JobTitleRolesServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Substitui a lista completa de perfis do cargo (ADR-030)."""

    _validate_query(NoQuery, request)
    roles = service.replace(principal, job_title_id, body.roles, access_token, correlation_id)

    return build_success_response(_present_job_title_roles(job_title_id, roles))


def _present_job_title_roles(job_title_id: str, roles: tuple[RoleRef, ...]) -> dict[str, Any]:
    """`JobTitleRolesEnvelope` do contrato."""

    return {
        "jobTitleId": job_title_id,
        "roles": [{"code": role.code, "name": role.name} for role in roles],
    }


@router.post("/invitations", operation_id="inviteUser", status_code=201)
def invite_user(
    request: Request,
    body: Annotated[InvitationInput, Body()],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: InvitationServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Convida um funcionario; so responde depois da senha temporaria e do e-mail (ADR-026)."""

    _validate_query(NoQuery, request)
    invited = service.invite(
        principal,
        InvitationRequest(
            email=body.email,
            property_id=body.officialLink.propertyId,
            sector_id=body.officialLink.sectorId,
            job_title_id=body.officialLink.jobTitleId,
            admission_date=body.admissionDate,
        ),
        access_token,
        correlation_id,
    )

    return build_success_response(_present_invited(invited))


@router.get("/invitations", operation_id="listInvitations")
def list_invitations(
    request: Request,
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: InvitationServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Convites pendentes enviados pelo solicitante, do mais recente para o mais antigo."""

    query = _validate_query(InvitationListQuery, request)
    result = service.list_invitations(
        principal,
        UserStatus(query.status) if query.status else None,
        query.page,
        query.pageSize,
        access_token,
        correlation_id,
    )

    return build_success_response(
        {
            "items": [_present_invited(item) for item in result.items],
            "pagination": {
                "page": result.page,
                "pageSize": result.page_size,
                "totalItems": result.total_items,
                "totalPages": result.total_pages,
            },
        }
    )


@router.get("/address-lookup", operation_id="lookupAddressByPostalCode", tags=["Perfil próprio"])
def lookup_address_by_postal_code(
    request: Request,
    principal: PrincipalDep,
    service: AddressLookupServiceDep,
) -> SuccessResponse:
    """Endereco do CEP pelo ViaCEP (ADR-027, TASK-USER-016).

    So exige autenticacao: o token e conferido pela Auth API antes da validacao, entao a
    consulta sem token responde 401 mesmo com o CEP invalido. CEP fora do formato responde
    400 sem chamar o ViaCEP. Sem cache nem limite proprio (decisao de 2026-10-23).
    Declarada antes de `/{id}`.
    """

    del principal  # so a autenticacao, sem permissao especifica
    query = _validate_query(AddressLookupQuery, request)
    address = service.lookup(normalize_postal_code(query.postalCode))

    return build_success_response(
        {
            "postalCode": address.postal_code,
            "street": address.street,
            "district": address.district,
            "city": address.city,
            "state": address.state,
        }
    )


@router.get(
    "/identity",
    operation_id="findUserIdentityByEmail",
    dependencies=[Depends(require_internal_consumer("findUserIdentityByEmail"))],
)
def find_user_identity_by_email(request: Request, queries: QueriesDep) -> SuccessResponse:
    query = _validate_query(IdentityByEmailQuery, request)

    return build_success_response(_present(queries.find_by_email(query.email)))


@router.get(
    "/links",
    operation_id="listPropertyUserLinks",
    dependencies=[Depends(require_internal_consumer("listPropertyUserLinks"))],
)
def list_property_user_links(
    request: Request,
    principal: InternalPrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    query = _validate_query(UserLinksQuery, request)
    result = queries.list_links(
        principal,
        query.propertyId,
        query.page,
        query.pageSize,
        sector_id=query.sectorId,
        search=query.search,
    )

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


@router.get(
    "/link-counts",
    operation_id="countPropertyUserLinks",
    dependencies=[Depends(require_internal_consumer("countPropertyUserLinks"))],
)
def count_property_user_links(
    request: Request,
    principal: InternalPrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    query = _validate_list_query(UserLinkCountsQuery, request)
    counts = queries.count_links(principal, query.propertyId)

    return build_success_response(
        {
            "items": [
                {
                    "propertyId": count.property_id,
                    "collaboratorsCount": count.collaborators_count,
                    "pendingInvitationsCount": count.pending_invitations_count,
                }
                for count in counts
            ]
        }
    )


@router.get(
    "/sector-link-counts",
    operation_id="countSectorUserLinks",
    dependencies=[Depends(require_internal_consumer("countSectorUserLinks"))],
)
def count_sector_user_links(
    request: Request,
    principal: InternalPrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    """Colaboradores e convites pendentes por setor e propriedade (TASK-USER-012)."""

    query = _validate_list_query(SectorLinkCountsQuery, request)
    counts = queries.count_sector_links(principal, query.sectorId, query.propertyId)

    return build_success_response(
        {
            "items": [
                {
                    "sectorId": count.sector_id,
                    "propertyId": count.property_id,
                    "linkedUsersCount": count.linked_users_count,
                    "pendingInvitationsCount": count.pending_invitations_count,
                }
                for count in counts
            ]
        }
    )


@router.get(
    "/structure-link-counts",
    operation_id="countStructureUserLinks",
    dependencies=[Depends(require_internal_consumer("countStructureUserLinks"))],
)
def count_structure_user_links(
    request: Request,
    principal: InternalPrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    """Colaboradores e convites pendentes por setor, por cargo ou por ambos (SPEC-010)."""

    query = _validate_list_query(StructureLinkCountsQuery, request)
    counts = queries.count_structure_links(
        principal,
        query.sectorId[0] if query.sectorId else None,
        query.jobTitleId or [],
    )

    return build_success_response(
        {
            "items": [
                {
                    "sectorId": count.sector_id,
                    "jobTitleId": count.job_title_id,
                    "linkedUsersCount": count.linked_users_count,
                    "pendingInvitationsCount": count.pending_invitations_count,
                }
                for count in counts
            ]
        }
    )


@router.get(
    "/property-job-titles",
    operation_id="listPropertyJobTitles",
    dependencies=[Depends(require_internal_consumer("listPropertyJobTitles"))],
)
def list_property_job_titles(
    request: Request,
    principal: InternalPrincipalDep,
    queries: LinkQueriesDep,
) -> SuccessResponse:
    """Cargos distintos dos colaboradores de cada propriedade (TASK-USER-012)."""

    query = _validate_list_query(PropertyJobTitlesQuery, request)
    job_titles = queries.list_job_titles(principal, query.propertyId)

    return build_success_response(
        {
            "items": [
                {"propertyId": property_id, "jobTitleIds": list(ids)}
                for property_id, ids in job_titles.items()
            ]
        }
    )


# Antes de qualquer `/{id}`, para `property-manager-candidates` nao virar identificador.
@router.get(
    "/property-manager-candidates",
    operation_id="listPropertyManagerCandidates",
    dependencies=[Depends(require_internal_consumer("listPropertyManagerCandidates"))],
)
def list_property_manager_candidates(
    request: Request,
    queries: CandidateQueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Candidatos a responsavel de propriedade. Somente leitura e idempotente (TASK-USER-011)."""

    query = _validate_query(PropertyManagerCandidatesQuery, request)
    candidates = queries.search(query.query, query.limit, correlation_id, query.propertyId)

    return build_success_response({"items": [_present_candidate(c) for c in candidates]})


# Tambem antes de qualquer `/{id}`, para `lookup` nao virar identificador.
@router.get(
    "/lookup",
    operation_id="lookupUsersByIds",
    dependencies=[Depends(require_internal_consumer("lookupUsersByIds"))],
)
def lookup_users_by_ids(
    request: Request,
    queries: LookupQueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Usuarios por identificador, em qualquer situacao, para Estrutura Organizacional.

    Somente leitura e idempotente (SPEC-013, T006; TASK-DOC-084). `managerCandidate` segue
    o criterio de `listPropertyManagerCandidates`, com o escopo por `propertyId` (SPEC-020);
    `status` e, com `sectorId`, `sectorCollaborator` vem da SPEC-009 (D4).
    """

    query = _validate_list_query(UserLookupQuery, request)
    if query.sectorId is not None and query.propertyId is None:
        # `sectorCollaborator` e calculado no par setor e propriedade (SPEC-009, D4).
        raise RequestValidationError(
            [{"loc": ("query", "propertyId"), "msg": "Obrigatorio com sectorId.", "type": "missing"}]
        )
    items = queries.lookup(query.id, query.propertyId, correlation_id, query.sectorId)

    return build_success_response({"items": [_present_lookup_item(item) for item in items]})


# Antes de qualquer `/{id}`, para `directory` nao virar identificador.
@router.get(
    "/directory",
    operation_id="listUserDirectory",
    dependencies=[Depends(require_internal_consumer("listUserDirectory"))],
)
def list_user_directory(request: Request, queries: ChatDirectoryQueriesDep) -> SuccessResponse:
    """Colaboradores ativos para o Chat e para Tarefas, pelo nome, sem contato (SPEC-022,
    DEC-003 q3, SPEC-035), com as permissoes `chat.*` de cada um (SPEC-023, ADR-045). Com
    `sectorId`, so os dos setores informados da propriedade, para a equipe do gestor
    (SPEC-038, D3)."""

    query = _validate_list_query(UserDirectoryQuery, request)
    if query.sectorId is not None and query.propertyId is None:
        # O setor so tem sentido dentro da propriedade (SPEC-038, D3).
        raise RequestValidationError(
            [{"loc": ("query", "propertyId"), "msg": "Obrigatorio com sectorId.", "type": "missing"}]
        )
    result = queries.list_active(
        query.search,
        query.page,
        query.pageSize,
        property_id=query.propertyId,
        exclude_chat_permission=query.excludeChatPermission,
        sector_ids=tuple(query.sectorId) if query.sectorId is not None else None,
    )

    return build_success_response(
        {
            "items": [_present_directory_entry(entry) for entry in result.items],
            "pagination": {
                "page": result.page,
                "pageSize": result.page_size,
                "totalItems": result.total_items,
                "totalPages": result.total_pages,
            },
        }
    )


@router.get(
    "/directory/lookup",
    operation_id="lookupUserDirectory",
    dependencies=[Depends(require_internal_consumer("lookupUserDirectory"))],
)
def lookup_user_directory(request: Request, queries: ChatDirectoryQueriesDep) -> SuccessResponse:
    """Colaboradores do Chat por identificador, em qualquer situacao (SPEC-022)."""

    query = _validate_list_query(UserDirectoryLookupQuery, request)

    return build_success_response(
        {"items": [_present_directory_entry(entry) for entry in queries.lookup(query.id)]}
    )


@router.get(
    "/{id}/identity",
    operation_id="getUserIdentity",
    dependencies=[Depends(require_internal_consumer("getUserIdentity"))],
)
def get_user_identity(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    queries: QueriesDep,
) -> SuccessResponse:
    _validate_query(NoQuery, request)

    return build_success_response(_present(queries.get_by_id(user_id)))


@router.get(
    "/{id}/official-link",
    operation_id="getUserOfficialLink",
    dependencies=[Depends(require_internal_consumer("getUserOfficialLink"))],
)
def get_user_official_link(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    queries: OfficialLinkQueriesDep,
) -> SuccessResponse:
    """Identificadores do vinculo oficial, para Estrutura Organizacional avaliar o escopo.

    Somente leitura e idempotente. Sem nomes e sem dados pessoais (SPEC-020, ADR-007).
    """

    _validate_query(NoQuery, request)
    found = queries.get(user_id)
    data: dict[str, Any] = {"id": found.user_id}
    if found.link is not None:
        data["officialLink"] = {
            "propertyId": found.link.property_id,
            "sectorId": found.link.sector_id,
            "jobTitleId": found.link.job_title_id,
        }

    return build_success_response(data)


@router.get(
    "/{id}/authorization",
    operation_id="getUserAuthorization",
    dependencies=[Depends(require_internal_consumer("getUserAuthorization"))],
)
def get_user_authorization(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    queries: AuthorizationQueriesDep,
) -> SuccessResponse:
    """Perfis e permissoes do usuario. Somente leitura e idempotente (ADR-007, ADR-030)."""

    _validate_query(NoQuery, request)

    return build_success_response(_present_authorization(queries.get(user_id)))


@router.get("/{id}/roles", operation_id="getUserRoles")
def get_user_roles(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    principal: PrincipalDep,
    service: UserRolesServiceDep,
) -> SuccessResponse:
    """Perfis do usuario, do vinculo entre usuario e perfil (ADR-030)."""

    _validate_query(NoQuery, request)

    return build_success_response(
        _present_user_roles(user_id, service.get(principal, user_id))
    )


@router.put("/{id}/roles", operation_id="replaceUserRoles")
def replace_user_roles(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    body: Annotated[RoleCodesInput, Body()],
    principal: PrincipalDep,
    service: UserRolesServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Substitui os perfis do usuario e so responde depois da invalidacao do cache (ADR-030)."""

    _validate_query(NoQuery, request)
    roles = service.replace(principal, user_id, body.roles, correlation_id)

    return build_success_response(_present_user_roles(user_id, roles))


def _present_user_roles(user_id: str, roles: tuple[RoleRef, ...]) -> dict[str, Any]:
    """`UserRolesEnvelope` do contrato."""

    return {
        "userId": user_id,
        "roles": [{"code": role.code, "name": role.name} for role in roles],
    }


@router.post("/{id}/invitation/resend", operation_id="resendInvitation")
def resend_invitation(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: InvitationServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Reenvia o convite; so responde depois da nova senha temporaria e do e-mail (ADR-026)."""

    _validate_query(NoQuery, request)
    user = service.resend(principal, user_id, access_token, correlation_id)

    return build_success_response(_present_invited(user))


@router.post("/{id}/invitation/cancel", operation_id="cancelInvitation")
def cancel_invitation(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    service: InvitationServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cancela o convite; so responde depois da revogacao da senha temporaria (ADR-026)."""

    _validate_query(NoQuery, request)
    user = service.cancel(principal, user_id, access_token, correlation_id)

    return build_success_response(_present_invited(user))


@router.post(
    "/invitations/pending-cancellations",
    operation_id="cancelPendingInvitations",
    dependencies=[Depends(require_internal_consumer("cancelPendingInvitations"))],
)
def cancel_pending_invitations(
    request: Request,
    body: Annotated[PendingInvitationCancellationInput, Body()],
    principal: InternalPrincipalDep,
    service: InvitationBatchCancellationDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Cancela os convites pendentes afetados por uma operacao de Estrutura Organizacional.

    Nao confere permissao de usuario: Estrutura ja conferiu a da operacao dela, e o usuario do
    token encaminhado e so o autor registrado (SPEC-010, D14; ADR-026).
    """

    _validate_query(NoQuery, request)
    cancelled_count = service.cancel(
        BatchCancellation(
            operation_key=body.operationKey,
            reason=body.reason,
            origin=CancellationOrigin(
                operation=body.origin.operation,
                resource_type=body.origin.resourceType,
                resource_id=body.origin.resourceId,
            ),
        ),
        [
            InvitationTarget(
                property_ids=frozenset(target.propertyIds) if target.propertyIds else None,
                sector_id=target.sectorId,
                job_title_id=target.jobTitleId,
            )
            for target in body.targets
        ],
        principal.user_id,
        correlation_id,
    )

    return build_success_response(
        {"operationKey": body.operationKey, "cancelledCount": cancelled_count}
    )


@router.post("/{id}/inactivate", operation_id="inactivateUser")
def inactivate_user(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    body: Annotated[InactivationInput, Body()],
    principal: PrincipalDep,
    service: InactivationServiceDep,
    access_token: AccessTokenDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Inativa o usuario e so responde depois da revogacao das sessoes (ADR-016, ADR-025).

    Encerra as responsabilidades pela propriedade antes da revogacao (SPEC-013, ADR-040).
    """

    _validate_query(NoQuery, request)
    user = service.inactivate(
        principal,
        user_id,
        body.reason,
        correlation_id,
        primary_managers=primary_manager_choices(body.primaryManagers),
        access_token=access_token,
    )

    return build_success_response(_present_inactivated(user, viewer=principal))


def primary_manager_choices(
    items: list[PrimaryManagerReplacementInput] | None,
) -> tuple[PrimaryManagerChoice, ...] | None:
    """`primaryManagers` do corpo; nulo quando nao veio (SPEC-013, FR-013)."""

    if items is None:
        return None

    return tuple(PrimaryManagerChoice(item.propertyId, item.userId) for item in items)


@router.get("", operation_id="listUsers")
def list_users(
    request: Request,
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    queries: UserQueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Listagem paginada com busca e filtros; sem `status`, sem os inativos (RN-ORG-167)."""

    query = _validate_query(UserListQuery, request)
    result = queries.list(
        principal,
        UserSearch(
            text=query.search,
            statuses=statuses_of(query.status),
            role=query.role,
            property_id=query.propertyId,
            sector_id=query.sectorId,
            job_title_id=query.jobTitleId,
            created_from=query.createdFrom,
            created_to=query.createdTo,
            sort_by=UserSortField(query.sortBy),
            descending=query.sortOrder == "desc",
        ),
        query.page,
        query.pageSize,
        access_token,
        correlation_id,
    )

    return build_success_response(
        {
            # O contrato permite omitir `manager` nos itens da lista.
            "items": [
                _present_user(item, with_manager=False, viewer=principal) for item in result.items
            ],
            "pagination": {
                "page": result.page,
                "pageSize": result.page_size,
                "totalItems": result.total_items,
                "totalPages": result.total_pages,
            },
        }
    )


@router.get(
    "/job-title-link-counts",
    operation_id="countJobTitleUserLinks",
    dependencies=[Depends(require_internal_consumer("countJobTitleUserLinks"))],
)
def count_job_title_user_links(
    request: Request,
    principal: InternalPrincipalDep,
    queries: JobTitleLinkCountQueriesDep,
) -> SuccessResponse:
    """Colaboradores e propriedades por cargo (SPEC-011, D1)."""

    query = _validate_list_query(JobTitleLinkCountsQuery, request)
    counts = queries.count(principal, query.jobTitleId, next(iter(query.sectorId), None))

    return build_success_response(
        {
            "items": [
                {
                    "jobTitleId": job_title_id,
                    "linkedUsersCount": count.linked_users_count,
                    "propertiesCount": count.properties_count,
                }
                for job_title_id, count in counts.items()
            ]
        }
    )


@router.get(
    "/job-title-user-previews",
    operation_id="listJobTitleUserPreviews",
    dependencies=[Depends(require_internal_consumer("listJobTitleUserPreviews"))],
)
def list_job_title_user_previews(
    request: Request,
    principal: InternalPrincipalDep,
    queries: JobTitleLinkCountQueriesDep,
) -> SuccessResponse:
    """Previa dos colaboradores de um cargo e o total (SPEC-011, D6)."""

    query = _validate_query(JobTitleUserPreviewsQuery, request)
    result = queries.previews(principal, query.jobTitleId, query.limit)
    data: dict[str, object] = {
        "items": [
            {"id": user.user_id, "name": user.name, "propertyId": user.property_id}
            for user in result.items
        ]
    }
    if result.total_count is not None:
        data["totalCount"] = result.total_count

    return build_success_response(data)


@router.get(
    "/property-user-previews",
    operation_id="listPropertyUserPreviews",
    dependencies=[Depends(require_internal_consumer("listPropertyUserPreviews"))],
)
def list_property_user_previews(
    request: Request,
    principal: InternalPrincipalDep,
    queries: PropertyUserPreviewQueriesDep,
) -> SuccessResponse:
    """Ate `limit` colaboradores de cada propriedade no alcance (SPEC-011, D5)."""

    query = _validate_list_query(PropertyUserPreviewsQuery, request)
    previews = queries.previews(
        principal, query.propertyId, next(iter(query.limit), DEFAULT_PREVIEW_LIMIT)
    )

    return build_success_response(
        {
            "items": [
                {
                    "propertyId": property_id,
                    "users": [{"id": user.user_id, "name": user.name} for user in users],
                }
                for property_id, users in previews.items()
            ]
        }
    )


# Depois das rotas fixas de `GET /users/...`, para `{id}` nao capturar `invitations`,
# `identity`, `links`, `link-counts`, `sector-link-counts`, `structure-link-counts`,
# `property-job-titles`, `property-manager-candidates`, `lookup`, `directory` e as da
# SPEC-011.
@router.get("/{id}", operation_id="getUser")
def get_user(
    request: Request,
    user_id: Annotated[str, Path(alias="id", min_length=1, max_length=64)],
    principal: PrincipalDep,
    access_token: AccessTokenDep,
    queries: UserQueriesDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Detalhe do usuario, inclusive inativo, com gestor derivado da estrutura (RN-ORG-113)."""

    _validate_query(NoQuery, request)
    view = queries.get(principal, user_id, access_token, correlation_id)

    return build_success_response(
        _present_user(view, with_manager=True, viewer=principal, with_address=True)
    )


@catalog_router.put(
    "/{service}",
    operation_id="registerPermissionCatalog",
    dependencies=[Depends(require_internal_consumer("registerPermissionCatalog"))],
)
def register_permission_catalog(
    request: Request,
    service: Annotated[str, Path(min_length=1, max_length=50, pattern=SERVICE_PREFIX_PATTERN)],
    catalog: Annotated[PermissionCatalogInput, Body()],
    catalog_service: CatalogServiceDep,
    correlation_id: CorrelationIdDep,
) -> SuccessResponse:
    """Substitui o catalogo de permissoes do servico (ADR-007, ADR-030)."""

    _validate_query(NoQuery, request)
    change = catalog_service.register(
        service,
        [
            PermissionDefinition(
                item.code,
                item.description,
                tuple(item.allowedScopes),
                included_in_admin=item.includedInAdmin,
            )
            for item in catalog.permissions
        ],
        correlation_id,
    )

    return build_success_response(
        {
            "service": change.service,
            "registered": change.registered,
            "discontinued": list(change.discontinued),
        }
    )


def _present_authorization(authorization: UserAuthorization) -> dict[str, object]:
    """`UserAuthorizationEnvelope`: permissao irrestrita sai sem `scope`."""

    return {
        "userId": authorization.user_id,
        "roles": list(authorization.roles),
        "permissions": [
            {"code": grant.code, "scope": grant.scope.value}
            if grant.scope is not None
            else {"code": grant.code}
            for grant in authorization.permissions
        ],
    }


def _present_inactivated(user: InactivatedUser, *, viewer: Principal) -> dict[str, Any]:
    """`User` do contrato. Sem `officialLink` (inativo) e sem documentos, que ainda nao
    existem no servico; o motivo vai em `inactivationReason`. O e-mail segue a regra de
    `getUser` (ADR-055, item 1)."""

    item: dict[str, Any] = {"id": user.user_id}
    if user.first_name and user.last_name:
        item |= {
            "name": f"{user.first_name} {user.last_name}",
            "firstName": user.first_name,
            "lastName": user.last_name,
        }

    item |= _present_personal_data(
        can_see_full_data(viewer, user.user_id), email=user.email
    )

    return item | {
        "status": UserStatus.INACTIVE.value,
        "documentFileIds": [],
        "createdAt": _utc(user.created_at),
        "inactivationReason": user.reason,
    }


def _present_invited(user: InvitedUser) -> dict[str, Any]:
    """`User` do contrato para o convidado: sem nome, que vem do autocadastro, e sem
    documentos, que ainda nao existem no servico."""

    item: dict[str, Any] = {
        "id": user.user_id,
        "email": user.email,
        "status": user.status.value,
        "officialLink": {
            "property": {"id": user.link.property.id, "name": user.link.property.name},
            "sector": {"id": user.link.sector.id, "name": user.link.sector.name},
            "jobTitle": {"id": user.link.job_title.id, "name": user.link.job_title.name},
        },
    }
    if user.admission_date is not None:
        item["admissionDate"] = user.admission_date.isoformat()
    # `Invitation` exige quem convidou e um envio concluido; sem eles, fica de fora.
    if user.inviter is not None and user.sent_at is not None and user.expires_at is not None:
        item["invitation"] = {
            "invitedBy": {"id": user.inviter.user_id, "name": user.inviter.name},
            "sentAt": _utc(user.sent_at),
            "expiresAt": _utc(user.expires_at),
        }

    return item | {"documentFileIds": [], "createdAt": _utc(user.created_at)}


def _present_user(
    view: UserView,
    *,
    with_manager: bool,
    viewer: Principal | None = None,
    with_address: bool = False,
    with_full_email: bool = False,
) -> dict[str, Any]:
    """`User` do contrato, com os dados pessoais que `viewer` pode ver (ADR-055).

    CPF, e-mail e telefone saem completos para quem tem `users.personalData.read` e para a
    propria pessoa; para os demais, e sem `viewer`, saem mascarados. O endereco so sai com
    `with_address`, no detalhe, para quem ve o dado completo. `with_full_email` e de
    `getMyProfile`, que acrescenta os proprios dados, e de `transferUser`, ate a SPEC-018:
    o e-mail sai completo, e o CPF e o telefone ficam de fora, sem mascara.

    A foto so a propria pessoa ve, em `getMyProfile`. Documentos ainda nao existem no
    servico, e `documentFileIds` vem sempre vazio. O inativo traz o motivo em
    `inactivationReason` (TASK-USER-007)."""

    record = view.record
    full_data = viewer is not None and can_see_full_data(viewer, record.user_id)
    item: dict[str, Any] = {"id": record.user_id}
    if record.first_name and record.last_name:
        item |= {
            "name": f"{record.first_name} {record.last_name}",
            "firstName": record.first_name,
            "lastName": record.last_name,
        }
    if with_full_email:
        item["email"] = record.email
    else:
        item |= _present_personal_data(
            full_data, email=record.email, cpf=record.cpf, phone=record.phone
        )
    item["status"] = record.status.value
    if view.link is not None:
        item["officialLink"] = {
            "property": {"id": view.link.property.id, "name": view.link.property.name},
            "sector": {"id": view.link.sector.id, "name": view.link.sector.name},
            "jobTitle": {"id": view.link.job_title.id, "name": view.link.job_title.name},
        }
    if record.admission_date is not None:
        item["admissionDate"] = record.admission_date.isoformat()
    if with_manager and view.manager is not None:
        item["manager"] = {"id": view.manager.id, "name": view.manager.name}
    # `Invitation` so nas situacoes de convite, com um envio concluido e com quem convidou.
    inviter_name = _inviter_name(record.inviter, viewer, with_full_email)
    if (
        record.status in INVITATION_STATUSES
        and record.inviter is not None
        and inviter_name is not None
        and record.sent_at is not None
        and record.expires_at is not None
    ):
        item["invitation"] = {
            "invitedBy": {"id": record.inviter.user_id, "name": inviter_name},
            "sentAt": _utc(record.sent_at),
            "expiresAt": _utc(record.expires_at),
        }

    if with_address and full_data and record.address is not None:
        item["address"] = _present_address(record.address)

    # Documentos ainda nao existem no servico: `documentFileIds` vem sempre vazio.
    item |= {"documentFileIds": [], "createdAt": _utc(record.created_at)}
    if record.inactivation_reason is not None:
        item["inactivationReason"] = record.inactivation_reason

    return item


def _present_personal_data(
    full_data: bool, *, email: str, cpf: str | None = None, phone: str | None = None
) -> dict[str, str]:
    """CPF, e-mail e telefone, completos ou mascarados, nunca os dois; o dado que nao existe
    ou esta fora do formato fica de fora (ADR-055, itens 3 e 4)."""

    if full_data:
        fields = {"email": email, "cpf": cpf, "phone": phone}
    else:
        fields = {
            "maskedEmail": mask_email(email),
            "maskedCpf": mask_cpf(cpf),
            "maskedPhone": mask_phone(phone),
        }

    return {name: value for name, value in fields.items() if value is not None}


def _inviter_name(
    inviter: Inviter | None, viewer: Principal | None, with_full_email: bool
) -> str | None:
    """Nome de quem convidou. Sem nome, o valor e o e-mail da pessoa, com a mesma regra do
    `email` dela, e nao a do usuario consultado."""

    if inviter is None:
        return None
    if not inviter.name_is_email or with_full_email:
        return inviter.name
    if viewer is not None and can_see_full_data(viewer, inviter.user_id):
        return inviter.name

    return mask_email(inviter.name)


def _present_address(address: PersonalAddress) -> dict[str, str]:
    """`Address` do contrato; numero e complemento so aparecem quando preenchidos."""

    return {
        "postalCode": address.postal_code,
        "street": address.street,
        **({"number": address.number} if address.number is not None else {}),
        **({"complement": address.complement} if address.complement is not None else {}),
        "district": address.district,
        "city": address.city,
        "state": address.state,
    }


def _utc(value: datetime) -> str:
    """ISO 8601 em UTC, com `Z`, como os exemplos do contrato."""

    aware = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return aware.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _present(identity: UserIdentity) -> dict[str, str]:
    """Somente os campos do `UserIdentity` do contrato."""

    return {"id": identity.user_id, "email": identity.email, "status": identity.status.value}


def _present_link(link: UserLink) -> dict[str, Any]:
    """`UserLink` do contrato; sem `name` enquanto o autocadastro nao e concluido."""

    item: dict[str, Any] = {"id": link.user_id}
    if link.name is not None:
        item["name"] = link.name

    return item | {"email": link.email, "sectorId": link.sector_id, "jobTitleId": link.job_title_id}


def _present_candidate(candidate: PropertyManagerCandidate) -> dict[str, str | None]:
    """`PropertyManagerCandidate` do contrato; `phone` omitido, porque nao e guardado.
    `propertyId` e `jobTitleId` so com vinculo oficial (SPEC-013, research D10)."""

    data = {"id": candidate.user_id, "name": candidate.name, "email": candidate.email}

    return data | _official_link_fields(candidate.property_id, candidate.job_title_id)


def _present_lookup_item(item: UserLookupItem) -> dict[str, Any]:
    """`UserLookupItem` do contrato; sem `name` enquanto o autocadastro nao e concluido.
    `propertyId` e `jobTitleId` so com vinculo oficial (SPEC-013, research D10)."""

    data: dict[str, Any] = {"id": item.user_id}
    if item.name is not None:
        data["name"] = item.name
    data |= {"managerCandidate": item.manager_candidate, "status": item.status.value}
    if item.sector_collaborator is not None:
        data["sectorCollaborator"] = item.sector_collaborator

    return data | _official_link_fields(item.property_id, item.job_title_id)


def _official_link_fields(property_id: str | None, job_title_id: str | None) -> dict[str, str]:
    optional = {"propertyId": property_id, "jobTitleId": job_title_id}

    return {key: value for key, value in optional.items() if value is not None}


def _present_directory_entry(entry: UserDirectoryEntry) -> dict[str, object]:
    """`UserDirectoryEntry` do contrato: nunca e-mail, telefone, CPF ou endereco. Os campos
    opcionais so aparecem quando preenchidos; `chatPermissions` vem sempre, vazio quando
    nao ha nenhuma (SPEC-023)."""

    item: dict[str, object] = {"id": entry.user_id}
    if entry.name is not None:
        item["name"] = entry.name
    item["status"] = entry.status.value
    optional = {
        "photoFileId": entry.photo_file_id,
        "propertyId": entry.property_id,
        "sectorId": entry.sector_id,
        "jobTitleId": entry.job_title_id,
    }

    return (
        item
        | {key: value for key, value in optional.items() if value is not None}
        | {"chatPermissions": list(entry.chat_permissions)}
    )


def _validate_list_query[ModelT: BaseModel](model: type[ModelT], request: Request) -> ModelT:
    """Valida parametros que o contrato permite repetir, como `propertyId` (ADR-011).

    Cada parametro chega como lista; os desconhecidos sao recusados pelo modelo.
    """

    params = {name: request.query_params.getlist(name) for name in request.query_params}
    try:
        return model.model_validate(params)
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


def _validate_query[ModelT: BaseModel](model: type[ModelT], request: Request) -> ModelT:
    """Valida os parametros de consulta de forma estrita (ADR-011).

    Parametro repetido e recusado, em vez de valer so o ultimo valor. Um erro de validacao
    vira `RequestValidationError`, tratado como 400; qualquer outro `ValidationError`,
    levantado fora da entrada, continua sendo erro interno.
    """

    names = [name for name, _ in request.query_params.multi_items()]
    for name in names:
        if names.count(name) > 1:
            raise RequestValidationError(
                [{"loc": ("query", name), "msg": "Parametro repetido.", "type": "value_error"}]
            )

    try:
        return model.model_validate(dict(request.query_params))
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc
