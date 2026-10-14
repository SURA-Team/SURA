"""Dependencias FastAPI do org-api: configuracao, adaptadores, servico e usuario."""

from __future__ import annotations

import re
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header
from sqlalchemy.orm import Session, sessionmaker
from sura_common.tracing import (
    CORRELATION_ID_HEADER,
    generate_correlation_id,
    get_or_create_correlation_id,
)

from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.collaborator_counter import CollaboratorCounter
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.property_service import PropertyService
from org_api.domain.permissions import Principal
from org_api.infrastructure.audit import StructuredLogAuditTrail
from org_api.infrastructure.clients import (
    AuthApiPermissionResolver,
    CircuitBreaker,
    UsersApiLinkCountClient,
)
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from org_api.infrastructure.database import (
    JOB_TITLE_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    PostgresCodeSequence,
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
)
from org_api.settings import OrgSettings, load_org_settings


@lru_cache
def get_org_settings() -> OrgSettings:
    return load_org_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(create_database_engine(get_org_settings().database_url))


@lru_cache
def get_property_repository() -> PropertyRepository:
    return build_property_repository(get_org_settings())


@lru_cache
def get_job_title_repository() -> JobTitleRepository:
    return build_job_title_repository(get_org_settings())


@lru_cache
def get_job_title_code_sequence() -> CodeSequence:
    return build_job_title_code_sequence(get_org_settings())


@lru_cache
def get_audit_trail() -> AuditTrail:
    return StructuredLogAuditTrail(env=get_org_settings().sura_env)


def build_property_repository(settings: OrgSettings) -> PropertyRepository:
    """Escolhe o repositorio de propriedades pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresPropertyRepository(get_session_factory())

    return InMemoryPropertyRepository()


def build_job_title_repository(settings: OrgSettings) -> JobTitleRepository:
    """Escolhe o repositorio de cargos pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresJobTitleRepository(get_session_factory())

    return InMemoryJobTitleRepository()


def build_job_title_code_sequence(settings: OrgSettings) -> CodeSequence:
    """No PostgreSQL, a sequence do banco; em memoria, um contador do processo."""

    if settings.repository_backend == "postgres":
        return PostgresCodeSequence(get_session_factory(), JOB_TITLE_CODE_SEQUENCE_NAME)

    return InMemoryCodeSequence()


@lru_cache
def get_users_api_client() -> UsersApiLinkCountClient:
    settings = get_org_settings()

    return UsersApiLinkCountClient(
        client=httpx.Client(
            base_url=settings.users_api_base_url,
            timeout=settings.users_api_timeout_seconds,
        ),
        circuit_breaker=CircuitBreaker(
            failure_threshold=settings.users_api_circuit_failure_threshold,
            reset_timeout_seconds=settings.users_api_circuit_reset_seconds,
        ),
        max_retries=settings.users_api_max_retries,
        failure_log=DependencyFailureLog("users-api", env=settings.sura_env),
    )


@lru_cache
def get_permission_resolver() -> PermissionResolver:
    settings = get_org_settings()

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
        failure_log=DependencyFailureLog("auth-api", env=settings.sura_env),
    )


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar dependencias."""

    access_token = _extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return access_token


def get_collaborator_counter(
    client: Annotated[UsersApiLinkCountClient, Depends(get_users_api_client)],
    access_token: Annotated[str, Depends(get_access_token)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
) -> CollaboratorCounter:
    """Contador do Servico de Usuarios ligado ao token e a correlacao da requisicao."""

    return client.for_request(access_token, correlation_id)


def get_property_service(
    repository: Annotated[PropertyRepository, Depends(get_property_repository)],
    collaborator_counter: Annotated[CollaboratorCounter, Depends(get_collaborator_counter)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> PropertyService:
    return PropertyService(
        repository=repository,
        collaborator_counter=collaborator_counter,
        audit_trail=audit_trail,
    )


def get_job_title_service(
    repository: Annotated[JobTitleRepository, Depends(get_job_title_repository)],
    code_sequence: Annotated[CodeSequence, Depends(get_job_title_code_sequence)],
    audit_trail: Annotated[AuditTrail, Depends(get_audit_trail)],
) -> JobTitleService:
    return JobTitleService(
        repository=repository,
        code_sequence=code_sequence,
        audit_trail=audit_trail,
    )


# O identificador vem do cliente e vai para a auditoria e para as dependencias. Fora
# de 128 caracteres ou com caracteres inesperados, e substituido.
CORRELATION_ID_MAX_LENGTH = 128
_CORRELATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]+$")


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


def get_principal(
    resolver: Annotated[PermissionResolver, Depends(get_permission_resolver)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    access_token: Annotated[str, Depends(get_access_token)],
) -> Principal:
    """Resolve o usuario autenticado pela Auth API (ADR-007)."""

    return resolver.resolve(access_token, correlation_id)


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
