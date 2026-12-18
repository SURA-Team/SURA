"""Dependencias FastAPI do notifications-api: configuracao, banco, identidade, catalogo,
diretorio de colaboradores e relogio.

O cliente de Usuarios leva o token de servico do notifications-api quando
`SERVICE_CLIENT_SECRET` esta configurado (ADR-031), com um circuit breaker por dependencia
para todo o processo.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session, sessionmaker
from sura_common.service_auth import ServiceTokenProvider
from sura_common.tracing import CORRELATION_ID_HEADER, get_or_create_correlation_id

from notifications_api.application.dispatch_notifications import (
    DispatchNotifications,
    DispatchPolicy,
)
from notifications_api.application.ports.identity import (
    AccessTokenRejectedError,
    Identity,
)
from notifications_api.application.ports.push_sender import PushSender
from notifications_api.application.ports.repositories import UnitOfWork
from notifications_api.application.ports.user_directory import UserDirectory
from notifications_api.domain.catalog import CATALOG, Catalog
from notifications_api.infrastructure.clients.auth_api_identity import AuthApiIdentity
from notifications_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from notifications_api.infrastructure.clients.dependency_failure_log import (
    DependencyFailureLog,
)
from notifications_api.infrastructure.clients.internal_http import InternalHttpCaller
from notifications_api.infrastructure.clients.service_token import (
    USERS_AUDIENCE,
    build_service_token_provider,
)
from notifications_api.infrastructure.clients.users_api_directory import (
    UsersApiDirectoryClient,
)
from notifications_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from notifications_api.infrastructure.json_logging import json_stdout_logger
from notifications_api.infrastructure.postgres_unit_of_work import PostgresUnitOfWork
from notifications_api.infrastructure.push.routing_sender import build_push_sender
from notifications_api.settings import (
    DependencySettings,
    NotificationsSettings,
    load_notifications_settings,
)

CORRELATION_ID_STATE = "correlation_id"
USER_ID_STATE = "user_id"


def utc_now() -> datetime:
    return datetime.now(UTC)


@lru_cache
def get_notifications_settings() -> NotificationsSettings:
    return load_notifications_settings()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    settings = get_notifications_settings()
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL deve ser informado para o notifications-api.")

    return create_session_factory(create_database_engine(settings.database_url))


def get_unit_of_work(
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> UnitOfWork:
    return PostgresUnitOfWork(session_factory)


def get_catalog() -> Catalog:
    """Catalogo de tipos (D6); os testes trocam por um com os tipos de teste."""

    return CATALOG


def get_clock() -> Callable[[], datetime]:
    """Relogio do servico; os testes trocam para fixar o instante."""

    return utc_now


def build_http_client(dependency: DependencySettings) -> httpx.Client:
    """Cliente HTTP sincrono de uma dependencia, com a URL-base e o timeout configurados."""

    return httpx.Client(base_url=dependency.base_url, timeout=dependency.timeout_seconds)


def build_circuit_breaker(dependency: DependencySettings) -> CircuitBreaker:
    return CircuitBreaker(
        failure_threshold=dependency.circuit_failure_threshold,
        reset_timeout_seconds=dependency.circuit_reset_seconds,
    )


@lru_cache
def get_service_token_provider() -> ServiceTokenProvider | None:
    """Um provedor por processo, para o token em cache valer entre requisicoes (ADR-031)."""

    return build_service_token_provider(get_notifications_settings())


def build_internal_caller(
    name: str, dependency: DependencySettings, env: str, audience: str
) -> InternalHttpCaller:
    """Chamadas a um servico, com um circuit breaker unico para todo o processo."""

    service_tokens = get_service_token_provider()

    return InternalHttpCaller(
        dependency=name,
        client=build_http_client(dependency),
        circuit_breaker=build_circuit_breaker(dependency),
        max_retries=dependency.max_retries,
        failure_log=DependencyFailureLog(name, env=env),
        service_tokens=service_tokens,
        audience=audience if service_tokens is not None else None,
    )


@lru_cache
def get_user_directory() -> UserDirectory:
    settings = get_notifications_settings()
    return UsersApiDirectoryClient(
        build_internal_caller("users-api", settings.users_api, settings.sura_env, USERS_AUDIENCE)
    )


@lru_cache
def get_identity() -> Identity:
    settings = get_notifications_settings()

    return AuthApiIdentity(
        client=build_http_client(settings.auth_api),
        circuit_breaker=build_circuit_breaker(settings.auth_api),
        max_retries=settings.auth_api.max_retries,
        failure_log=DependencyFailureLog("auth-api", env=settings.sura_env),
    )


@lru_cache
def get_push_sender() -> PushSender:
    """Emissor do ambiente (D8): simulado em `local` e `test`; FCM e APNs fora deles."""

    return build_push_sender(get_notifications_settings())


def build_dispatch_policy(settings: NotificationsSettings) -> DispatchPolicy:
    return DispatchPolicy(
        lease_seconds=settings.dispatch_lease_seconds,
        retry_min_seconds=settings.dispatch_retry_min_seconds,
        retry_max_seconds=settings.dispatch_retry_max_seconds,
        batch_size=settings.dispatch_batch_size,
        push_cutoff_seconds=settings.push_cutoff_seconds,
        retention_days=settings.retention_days,
    )


def get_dispatcher(
    unit_of_work: Annotated[UnitOfWork, Depends(get_unit_of_work)],
    directory: Annotated[UserDirectory, Depends(get_user_directory)],
    sender: Annotated[PushSender, Depends(get_push_sender)],
    catalog: Annotated[Catalog, Depends(get_catalog)],
    clock: Annotated[Callable[[], datetime], Depends(get_clock)],
    settings: Annotated[NotificationsSettings, Depends(get_notifications_settings)],
) -> DispatchNotifications:
    """Despacho dos eventos (D4), usado logo depois do 202 da publicacao."""

    return DispatchNotifications(
        unit_of_work=unit_of_work,
        directory=directory,
        sender=sender,
        catalog=catalog,
        clock=clock,
        policy=build_dispatch_policy(settings),
        env=settings.sura_env,
        logger=json_stdout_logger("notifications_api.dispatch"),
    )


def get_correlation_id(request: Request) -> str:
    """Identificador de correlacao da requisicao.

    Usa o `X-Correlation-ID` recebido quando valido; senao, gera um novo. O valor fica na
    requisicao, para os logs, as dependencias e a resposta usarem o mesmo.
    """

    correlation_id = getattr(request.state, CORRELATION_ID_STATE, None)
    if correlation_id is None:
        correlation_id = get_or_create_correlation_id(request.headers.get(CORRELATION_ID_HEADER))
        setattr(request.state, CORRELATION_ID_STATE, correlation_id)

    return correlation_id


def get_access_token(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str:
    """Bearer token da requisicao; sem ele, responde 401 sem consultar dependencias."""

    access_token = extract_bearer_token(authorization)
    if access_token is None:
        raise AccessTokenRejectedError

    return access_token


def get_current_user_id(
    request: Request,
    identity: Annotated[Identity, Depends(get_identity)],
    correlation_id: Annotated[str, Depends(get_correlation_id)],
    access_token: Annotated[str, Depends(get_access_token)],
) -> str:
    """Usuario autenticado das operacoes publicas, sem exigir permissao (D2).

    Sem token ou com token recusado, 401; senha temporaria, 403
    `AUTH_PASSWORD_CHANGE_REQUIRED`; Auth API fora, 503.
    """

    user_id = identity.authenticate(access_token, correlation_id)
    setattr(request.state, USER_ID_STATE, user_id)
    return user_id


def extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None

    scheme, _, token = authorization.strip().partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return None

    return token
