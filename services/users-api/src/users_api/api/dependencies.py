"""Dependencias FastAPI do users-api."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Annotated, cast

import httpx
from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker
from sura_common.tracing import (
    CORRELATION_ID_HEADER,
    generate_correlation_id,
    get_or_create_correlation_id,
)

from users_api.application.address_lookup_service import AddressLookupService
from users_api.application.authorization_queries import AuthorizationQueries
from users_api.application.chat_directory_queries import ChatDirectoryQueries
from users_api.application.identity_queries import IdentityQueries
from users_api.application.invitation_batch_cancellation import (
    InvitationBatchCancellationService,
)
from users_api.application.invitation_service import InvitationService
from users_api.application.job_title_link_count_queries import (
    JobTitleLinkCountQueries,
)
from users_api.application.job_title_roles_service import JobTitleRolesService
from users_api.application.official_link_queries import OfficialLinkQueries
from users_api.application.permission_catalog_service import PermissionCatalogService
from users_api.application.ports.active_structure import ActiveStructureReader
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import (
    AuthorizationRepository,
    PermissionCatalogRepository,
    RoleRepository,
)
from users_api.application.ports.chat_directory import ChatDirectory
from users_api.application.ports.chat_member_sync import ChatMemberSync
from users_api.application.ports.inactivation import (
    InactivationRepository,
    SessionRevoker,
)
from users_api.application.ports.invitation import (
    InvitationBatchRepository,
    InvitationRepository,
    StructureDirectory,
    TemporaryPasswordIssuer,
    TemporaryPasswordRevoker,
)
from users_api.application.ports.job_title_roles import (
    JobTitleDirectory,
    JobTitleRolesRepository,
)
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from users_api.application.ports.property_managers import PropertyManagers
from users_api.application.ports.reactivation import ReactivationRepository
from users_api.application.ports.structure_names import StructureNames
from users_api.application.ports.transfer import JobTitleHierarchy, TransferRepository
from users_api.application.ports.user_directory import UserDirectory
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.application.ports.user_lookup_repository import UserLookupRepository
from users_api.application.ports.user_repository import UserRepository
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
from users_api.application.user_queries import UserQueries
from users_api.application.user_reactivation_service import UserReactivationService
from users_api.application.user_roles_service import UserRolesService
from users_api.domain.permissions import Principal
from users_api.infrastructure.audit_trail import StructuredLogAuditTrail
from users_api.infrastructure.auth_api_cache_invalidator import (
    AuthApiAuthorizationCacheInvalidator,
)
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from users_api.infrastructure.clients.auth_api_session_revoker import (
    AuthApiSessionRevoker,
)
from users_api.infrastructure.clients.auth_api_temporary_password_issuer import (
    AuthApiTemporaryPasswordIssuer,
)
from users_api.infrastructure.clients.auth_api_temporary_password_revoker import (
    AuthApiTemporaryPasswordRevoker,
)
from users_api.infrastructure.clients.chat_api_member_sync import ChatApiMemberSync
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.org_api_active_structure import (
    OrgApiActiveStructure,
)
from users_api.infrastructure.clients.org_api_job_title_directory import (
    OrgApiJobTitleDirectory,
)
from users_api.infrastructure.clients.org_api_job_title_hierarchy import (
    OrgApiJobTitleHierarchy,
)
from users_api.infrastructure.clients.org_api_property_managers import (
    OrgApiPropertyManagers,
)
from users_api.infrastructure.clients.org_api_structure_directory import (
    OrgApiStructureDirectory,
)
from users_api.infrastructure.clients.org_api_structure_names import (
    OrgApiStructureNames,
)
from users_api.infrastructure.clients.service_token import (
    AUTH_AUDIENCE,
    ORG_AUDIENCE,
    build_service_token_provider,
    service_token_for,
)
from users_api.infrastructure.clients.viacep_address_provider import (
    ViaCepAddressProvider,
)
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_chat_directory import PostgresChatDirectory
from users_api.infrastructure.postgres_inactivation_repository import (
    PostgresInactivationRepository,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_job_title_roles_repository import (
    PostgresJobTitleRolesRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_reactivation_repository import (
    PostgresReactivationRepository,
)
from users_api.infrastructure.postgres_transfer_repository import (
    PostgresTransferRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.infrastructure.postgres_user_lookup_repository import (
    PostgresUserLookupRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.settings import UsersSettings, load_users_settings

# Mesmas regras do org-api para aceitar o X-Correlation-ID recebido.
CORRELATION_ID_MAX_LENGTH = 128
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")
# Sintaxe do Bearer (RFC 6750). Fora dela, 401 sem chamar a Auth API: um caractere nao
# ASCII nem chegaria a virar header da chamada.
_BEARER_TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9._~+/-]+=*$")
# Onde `get_principal` deixa quem chamou, para a auditoria do 403 (TASK-AUTH-028).
PRINCIPAL_STATE = "principal"


@lru_cache
def get_users_settings() -> UsersSettings:
    return load_users_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(create_database_engine(get_users_settings().database_url))


def get_user_repository() -> UserRepository:
    return PostgresUserRepository(get_session_factory())


def get_identity_queries(
    repository: Annotated[UserRepository, Depends(get_user_repository)],
) -> IdentityQueries:
    return IdentityQueries(repository)


def get_official_link_repository() -> OfficialLinkRepository:
    return PostgresOfficialLinkRepository(get_session_factory())


def get_official_link_queries(
    repository: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
) -> OfficialLinkQueries:
    return OfficialLinkQueries(repository)


def get_user_link_repository() -> UserLinkRepository:
    return PostgresUserLinkRepository(get_session_factory())


def get_user_link_queries(
    repository: Annotated[UserLinkRepository, Depends(get_user_link_repository)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
) -> UserLinkQueries:
    return UserLinkQueries(repository, links)


def get_job_title_link_count_queries(
    repository: Annotated[UserLinkRepository, Depends(get_user_link_repository)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
) -> JobTitleLinkCountQueries:
    return JobTitleLinkCountQueries(repository, links)


def get_property_user_preview_queries(
    repository: Annotated[UserLinkRepository, Depends(get_user_link_repository)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
) -> PropertyUserPreviewQueries:
    return PropertyUserPreviewQueries(repository, links)


def get_authorization_repository() -> PostgresAuthorizationRepository:
    return PostgresAuthorizationRepository(get_session_factory())


def get_authorization_queries(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    authorization: Annotated[AuthorizationRepository, Depends(get_authorization_repository)],
) -> AuthorizationQueries:
    return AuthorizationQueries(users, authorization)


def get_property_manager_candidate_queries(
    authorization: Annotated[AuthorizationRepository, Depends(get_authorization_repository)],
) -> PropertyManagerCandidateQueries:
    return PropertyManagerCandidateQueries(authorization, env=get_users_settings().sura_env)


def get_user_lookup_repository() -> UserLookupRepository:
    return PostgresUserLookupRepository(get_session_factory())


def get_user_lookup_queries(
    users: Annotated[UserLookupRepository, Depends(get_user_lookup_repository)],
    candidates: Annotated[
        PropertyManagerCandidateQueries, Depends(get_property_manager_candidate_queries)
    ],
) -> UserLookupQueries:
    """`lookupUsersByIds`, com o criterio de candidato da busca de candidatos (SPEC-013) e o
    vinculo oficial para `sectorCollaborator` (SPEC-009)."""

    return UserLookupQueries(users, candidates, env=get_users_settings().sura_env)


@lru_cache
def get_authorization_cache_invalidator() -> AuthorizationCacheInvalidator:
    settings = get_users_settings()

    return AuthApiAuthorizationCacheInvalidator(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
    )


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_users_settings()

    return AuthApiPermissionResolver(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.auth_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.auth_api_circuit_reset_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
        env=settings.sura_env,
    )


def get_audit_trail() -> AuditTrail:
    return StructuredLogAuditTrail(env=get_users_settings().sura_env)


def get_permission_catalog_service(
    repository: Annotated[PermissionCatalogRepository, Depends(get_authorization_repository)],
    invalidator: Annotated[
        AuthorizationCacheInvalidator, Depends(get_authorization_cache_invalidator)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> PermissionCatalogService:
    return PermissionCatalogService(repository, invalidator, audit_trail)


def get_role_service(
    repository: Annotated[RoleRepository, Depends(get_authorization_repository)],
    invalidator: Annotated[
        AuthorizationCacheInvalidator, Depends(get_authorization_cache_invalidator)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> RoleService:
    return RoleService(repository, invalidator, audit_trail)


def get_user_roles_service(
    repository: Annotated[RoleRepository, Depends(get_authorization_repository)],
    invalidator: Annotated[
        AuthorizationCacheInvalidator, Depends(get_authorization_cache_invalidator)
    ],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> UserRolesService:
    return UserRolesService(repository, invalidator, audit_trail)


def get_inactivation_repository() -> InactivationRepository:
    return PostgresInactivationRepository(get_session_factory())


@lru_cache
def get_session_revoker() -> SessionRevoker:
    settings = get_users_settings()

    return AuthApiSessionRevoker(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
        env=settings.sura_env,
    )


@lru_cache
def get_property_managers() -> PropertyManagers:
    """Responsaveis de propriedade em Estrutura Organizacional (SPEC-013, T057), com o
    token de servico do ADR-031 (revisao do Tech Lead de 2026-12-09 no #150)."""

    settings = get_users_settings()

    return OrgApiPropertyManagers(
        client=httpx.Client(
            base_url=settings.org_api_base_url,
            timeout=settings.org_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.org_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.org_api_circuit_reset_seconds,
        ),
        max_retries=settings.org_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), ORG_AUDIENCE),
    )


@lru_cache
def get_chat_member_sync() -> ChatMemberSync:
    """Aviso de situacao e lotacao ao Chat (`syncChatMember`, SPEC-022)."""

    settings = get_users_settings()

    return ChatApiMemberSync(
        client=httpx.Client(
            base_url=settings.chat_api_base_url,
            timeout=settings.chat_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.chat_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.chat_api_circuit_reset_seconds,
        ),
        max_retries=settings.chat_api_max_retries,
        env=settings.sura_env,
        service_tokens=build_service_token_provider(settings),
    )


@lru_cache
def get_job_title_hierarchy() -> JobTitleHierarchy:
    """Arvore de cargos de Estrutura, da transferencia e do convite (ADR-030).

    Mesmo cliente e circuit breaker da validacao do vinculo.
    """

    return OrgApiJobTitleHierarchy(cast(OrgApiStructureDirectory, get_structure_directory()))


def get_inactivation_requester_links() -> TransferRepository:
    """Vinculo e `admin` de quem inativa e de quem e inativado (travas do ADR-030)."""

    return PostgresTransferRepository(get_session_factory())


def get_user_inactivation_service(
    repository: Annotated[InactivationRepository, Depends(get_inactivation_repository)],
    revoker: Annotated[SessionRevoker, Depends(get_session_revoker)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    property_managers: Annotated[PropertyManagers, Depends(get_property_managers)],
    names: Annotated[UserRepository, Depends(get_user_repository)],
    chat_members: Annotated[ChatMemberSync, Depends(get_chat_member_sync)],
    structure_names: Annotated[StructureNames, Depends(get_structure_names)],
    transfers: Annotated[TransferRepository, Depends(get_inactivation_requester_links)],
    hierarchy: Annotated[JobTitleHierarchy, Depends(get_job_title_hierarchy)],
) -> UserInactivationService:
    return UserInactivationService(
        repository,
        revoker,
        audit_trail,
        chat_members,
        property_managers=property_managers,
        names=names,
        transfers=transfers,
        hierarchy=hierarchy,
        structure_names=structure_names,
    )


def get_job_title_roles_repository() -> JobTitleRolesRepository:
    return PostgresJobTitleRolesRepository(get_session_factory())


@lru_cache
def get_structure_names() -> StructureNames:
    """Nomes de propriedades e cargos no org-api, para o 409 do principal (SPEC-013,
    research D10), com o token de servico, como `get_property_managers`."""

    settings = get_users_settings()

    return OrgApiStructureNames(
        client=httpx.Client(
            base_url=settings.org_api_base_url,
            timeout=settings.org_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.org_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.org_api_circuit_reset_seconds,
        ),
        max_retries=settings.org_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), ORG_AUDIENCE),
    )


@lru_cache
def get_active_structure() -> ActiveStructureReader:
    """Estrutura ativa no org-api, para as opcoes de propriedade, setor e cargo (SPEC-019),
    com o token de servico para `estrutura-organizacional` (ADR-031)."""

    settings = get_users_settings()

    return OrgApiActiveStructure(
        client=httpx.Client(
            base_url=settings.org_api_base_url,
            timeout=settings.org_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.org_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.org_api_circuit_reset_seconds,
        ),
        max_retries=settings.org_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), ORG_AUDIENCE),
    )


@lru_cache
def get_job_title_directory() -> JobTitleDirectory:
    settings = get_users_settings()

    return OrgApiJobTitleDirectory(
        client=httpx.Client(
            base_url=settings.org_api_base_url,
            timeout=settings.org_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.org_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.org_api_circuit_reset_seconds,
        ),
        max_retries=settings.org_api_max_retries,
        env=settings.sura_env,
    )


def get_job_title_roles_service(
    repository: Annotated[JobTitleRolesRepository, Depends(get_job_title_roles_repository)],
    directory: Annotated[JobTitleDirectory, Depends(get_job_title_directory)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> JobTitleRolesService:
    return JobTitleRolesService(repository, directory, audit_trail)


def get_invitation_repository() -> InvitationRepository:
    return PostgresInvitationRepository(get_session_factory())


@lru_cache
def get_structure_directory() -> StructureDirectory:
    settings = get_users_settings()

    return OrgApiStructureDirectory(
        client=httpx.Client(
            base_url=settings.org_api_base_url,
            timeout=settings.org_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.org_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.org_api_circuit_reset_seconds,
        ),
        max_retries=settings.org_api_max_retries,
        env=settings.sura_env,
    )


@lru_cache
def get_temporary_password_issuer() -> TemporaryPasswordIssuer:
    settings = get_users_settings()

    return AuthApiTemporaryPasswordIssuer(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), AUTH_AUDIENCE),
    )


@lru_cache
def get_temporary_password_revoker() -> TemporaryPasswordRevoker:
    settings = get_users_settings()

    return AuthApiTemporaryPasswordRevoker(
        client=httpx.Client(
            base_url=settings.auth_api_base_url,
            timeout=settings.auth_api_timeout_seconds,
        ),
        max_retries=settings.auth_api_max_retries,
        env=settings.sura_env,
        service_token=service_token_for(build_service_token_provider(settings), AUTH_AUDIENCE),
    )


def get_invitation_service(
    repository: Annotated[InvitationRepository, Depends(get_invitation_repository)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    issuer: Annotated[TemporaryPasswordIssuer, Depends(get_temporary_password_issuer)],
    revoker: Annotated[TemporaryPasswordRevoker, Depends(get_temporary_password_revoker)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
    hierarchy: Annotated[JobTitleHierarchy, Depends(get_job_title_hierarchy)],
) -> InvitationService:
    return InvitationService(
        repository, structure, issuer, revoker, audit_trail, links, hierarchy
    )


def get_invitation_batch_cancellation_service(
    repository: Annotated[InvitationBatchRepository, Depends(get_invitation_repository)],
    revoker: Annotated[TemporaryPasswordRevoker, Depends(get_temporary_password_revoker)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> InvitationBatchCancellationService:
    return InvitationBatchCancellationService(repository, revoker, audit_trail)


def get_user_directory() -> UserDirectory:
    return PostgresUserDirectory(get_session_factory())


def get_reactivation_repository() -> ReactivationRepository:
    return PostgresReactivationRepository(get_session_factory())


def get_user_reactivation_service(
    repository: Annotated[ReactivationRepository, Depends(get_reactivation_repository)],
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    issuer: Annotated[TemporaryPasswordIssuer, Depends(get_temporary_password_issuer)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    chat_members: Annotated[ChatMemberSync, Depends(get_chat_member_sync)],
) -> UserReactivationService:
    return UserReactivationService(
        repository, users, structure, issuer, audit_trail, chat_members
    )


def get_chat_directory() -> ChatDirectory:
    return PostgresChatDirectory(get_session_factory())


def get_chat_directory_queries(
    directory: Annotated[ChatDirectory, Depends(get_chat_directory)],
) -> ChatDirectoryQueries:
    return ChatDirectoryQueries(directory)


def get_user_queries(
    users: Annotated[UserDirectory, Depends(get_user_directory)],
    invitations: Annotated[InvitationRepository, Depends(get_invitation_repository)],
    structure: Annotated[StructureDirectory, Depends(get_structure_directory)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
    links: Annotated[OfficialLinkRepository, Depends(get_official_link_repository)],
) -> UserQueries:
    return UserQueries(users, invitations, structure, audit_trail, links)


@lru_cache
def get_address_lookup_service() -> AddressLookupService:
    """`lookupAddressByPostalCode`: ViaCEP real, sem cache nem limite proprio (TASK-USER-016).

    Nao ha implementacao simulada selecionavel por configuracao: os testes trocam esta
    dependencia por um duble, e nenhum ambiente a escolhe (limite 1 do ADR-021).
    """

    settings = get_users_settings()

    return AddressLookupService(
        provider=ViaCepAddressProvider(
            client=httpx.Client(
                base_url=settings.viacep_base_url,
                timeout=settings.viacep_timeout_seconds,
            ),
            circuit_breaker=CircuitBreaker(
                failure_threshold=settings.viacep_circuit_failure_threshold,
                reset_timeout_seconds=settings.viacep_circuit_reset_seconds,
            ),
            max_retries=settings.viacep_max_retries,
            env=settings.sura_env,
        ),
    )


def get_correlation_id(
    correlation_id: Annotated[str | None, Header(alias=CORRELATION_ID_HEADER)] = None,
) -> str:
    """Usa o X-Correlation-ID recebido quando valido; senao, gera um novo."""

    normalized = get_or_create_correlation_id(correlation_id)
    if len(normalized) > CORRELATION_ID_MAX_LENGTH or not _CORRELATION_ID_PATTERN.fullmatch(
        normalized
    ):
        return generate_correlation_id()

    return normalized


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar a Auth API."""

    return parse_bearer_token(authorization)


def parse_bearer_token(authorization: str | None) -> str:
    """Token de um cabecalho `Bearer`; ausente ou fora da sintaxe, levanta o erro do 401."""

    scheme, _, token = (authorization or "").strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not _BEARER_TOKEN_PATTERN.fullmatch(token):
        raise AccessTokenRejectedError

    return token


def get_principal(
    request: Request,
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> Principal:
    """Permissoes de quem chama, resolvidas pela Auth API (ADR-007).

    Fica na requisicao para o evento do 403 identificar o usuario (TASK-AUTH-028).
    """

    principal = resolver.resolve(access_token, correlation_id)
    setattr(request.state, PRINCIPAL_STATE, principal)

    return principal
