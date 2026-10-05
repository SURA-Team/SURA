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

from org_api.application.ports.audit_repository import AuditRepository
from org_api.application.ports.collaborator_counter import CollaboratorCounter
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PermissionResolver,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.property_service import PropertyService
from org_api.domain.permissions import Principal
from org_api.infrastructure.clients import (
    AuthApiPermissionResolver,
    CircuitBreaker,
    UnavailableCollaboratorCounter,
)
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryPropertyRepository,
    PostgresAuditRepository,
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
def get_audit_repository() -> AuditRepository:
    return build_audit_repository(get_org_settings())


def build_property_repository(settings: OrgSettings) -> PropertyRepository:
    """Escolhe o repositorio de propriedades pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresPropertyRepository(get_session_factory())

    return InMemoryPropertyRepository()


def build_audit_repository(settings: OrgSettings) -> AuditRepository:
    """Escolhe o repositorio de auditoria pelo ORG_REPOSITORY_BACKEND."""

    if settings.repository_backend == "postgres":
        return PostgresAuditRepository(get_session_factory())

    return InMemoryAuditRepository()


@lru_cache
def get_collaborator_counter() -> CollaboratorCounter:
    return UnavailableCollaboratorCounter()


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
    )


def get_property_service(
    repository: Annotated[PropertyRepository, Depends(get_property_repository)],
    audit_repository: Annotated[AuditRepository, Depends(get_audit_repository)],
    collaborator_counter: Annotated[CollaboratorCounter, Depends(get_collaborator_counter)],
) -> PropertyService:
    return PropertyService(
        repository=repository,
        audit_repository=audit_repository,
        collaborator_counter=collaborator_counter,
    )


# O identificador vem do cliente e vai para a auditoria (coluna de 128 caracteres) e
# para a Auth API. Fora desse tamanho ou com caracteres inesperados, e substituido.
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
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> Principal:
    """Resolve o usuario autenticado; sem Bearer token, responde 401 sem consultar."""

    access_token = _extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return resolver.resolve(access_token, correlation_id)


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
