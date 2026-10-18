"""Dependencias FastAPI do users-api."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header
from sqlalchemy.orm import Session, sessionmaker
from sura_common.tracing import get_or_create_correlation_id

from users_api.application.authorization_queries import AuthorizationQueries
from users_api.application.identity_queries import IdentityQueries
from users_api.application.permission_catalog_service import PermissionCatalogService
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import (
    AuthorizationRepository,
    PermissionCatalogRepository,
)
from users_api.application.ports.user_repository import UserRepository
from users_api.infrastructure.audit_trail import StructuredLogAuditTrail
from users_api.infrastructure.auth_api_cache_invalidator import (
    AuthApiAuthorizationCacheInvalidator,
)
from users_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_authorization_repository import (
    PostgresAuthorizationRepository,
)
from users_api.infrastructure.postgres_user_repository import PostgresUserRepository
from users_api.settings import UsersSettings, load_users_settings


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


def get_authorization_repository() -> PostgresAuthorizationRepository:
    return PostgresAuthorizationRepository(get_session_factory())


def get_authorization_queries(
    users: Annotated[UserRepository, Depends(get_user_repository)],
    authorization: Annotated[AuthorizationRepository, Depends(get_authorization_repository)],
) -> AuthorizationQueries:
    return AuthorizationQueries(users, authorization)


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


def get_correlation_id(
    x_correlation_id: Annotated[str | None, Header(max_length=128)] = None,
) -> str:
    """Identificador de correlacao recebido, ou um novo, propagado a auditoria e a Auth API."""

    return get_or_create_correlation_id(x_correlation_id)
