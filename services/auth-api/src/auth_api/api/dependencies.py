"""Dependencias HTTP do auth-api."""

from __future__ import annotations

from typing import Annotated, NoReturn

from fastapi import Depends, Header, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sura_common.responses import ErrorResponse, build_error_response

from auth_api.application.auth_service import (
    AUTH_ACCESS_TOKEN_FAILED_CODE,
    AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
    AuthenticatedContext,
    AuthService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.rate_limiter import RateLimiter
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
)
from auth_api.settings import AuthSettings, load_auth_settings


class EmptyUserRepository:
    """Repositorio vazio ate existir persistencia real de usuarios no auth-api."""

    def get_by_email(self, email: str) -> User | None:
        del email

        return None


_session_repository = InMemorySessionRepository()
_refresh_token_repository = InMemoryRefreshTokenRepository()
_audit_repository = InMemoryAuditRepository()
_rate_limiter = InMemoryRateLimiter()


def get_auth_settings() -> AuthSettings:
    """Carrega configuracoes de auth para dependencias HTTP."""

    return load_auth_settings()


def get_auth_service() -> AuthService:
    """Monta AuthService com dependencias substituiveis nos testes HTTP."""

    settings = get_auth_settings()
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=_refresh_token_repository,
    )

    return AuthService(
        EmptyUserRepository(),
        PasswordService(),
        token_service,
        settings=settings,
        session_repository=_session_repository,
        refresh_token_repository=_refresh_token_repository,
        audit_repository=_audit_repository,
    )


def get_rate_limiter() -> RateLimiter:
    """Retorna rate limiter compartilhado para rotas sensiveis."""

    return _rate_limiter


class AuthenticationRequiredError(Exception):
    """Erro HTTP seguro para falhas de autenticacao de rotas protegidas."""

    def __init__(self, response: ErrorResponse) -> None:
        self.response = response


async def authentication_required_exception_handler(
    request: Request,
    exc: AuthenticationRequiredError,
) -> JSONResponse:
    """Converte falhas de autenticacao no envelope padrao do projeto."""

    del request

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=jsonable_encoder(exc.response),
    )


def get_current_auth_context(
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    auth_service: AuthService = Depends(get_auth_service),
) -> AuthenticatedContext:
    """Valida Authorization Bearer e retorna contexto autenticado reutilizavel."""

    access_token = _extract_bearer_token(authorization)

    if access_token is None:
        _raise_authentication_required()

    context = auth_service.get_authenticated_context(access_token)

    if context is None:
        _raise_authentication_required()

    return context


def _extract_bearer_token(authorization: str | None) -> str | None:
    """Extrai token Bearer sem aceitar header ausente, invalido ou vazio."""

    if authorization is None:
        return None

    scheme, separator, token = authorization.partition(" ")

    if not separator or scheme.lower() != "bearer":
        return None

    normalized_token = token.strip()

    if not normalized_token:
        return None

    return normalized_token


def _raise_authentication_required() -> NoReturn:
    raise AuthenticationRequiredError(
        build_error_response(
            code=AUTH_ACCESS_TOKEN_FAILED_CODE,
            message=AUTH_ACCESS_TOKEN_FAILED_MESSAGE,
        )
    )
