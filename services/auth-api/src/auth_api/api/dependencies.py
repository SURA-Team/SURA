"""Dependencias HTTP do auth-api."""

from __future__ import annotations

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
)
from auth_api.settings import load_auth_settings


class EmptyUserRepository:
    """Repositorio vazio ate existir persistencia real de usuarios no auth-api."""

    def get_by_email(self, email: str) -> User | None:
        del email

        return None


_session_repository = InMemorySessionRepository()
_refresh_token_repository = InMemoryRefreshTokenRepository()


def get_auth_service() -> AuthService:
    """Monta AuthService com dependencias substituiveis nos testes HTTP."""

    settings = load_auth_settings()
    token_service = JwtTokenService(settings=settings)

    return AuthService(
        EmptyUserRepository(),
        PasswordService(),
        token_service,
        settings=settings,
        session_repository=_session_repository,
        refresh_token_repository=_refresh_token_repository,
    )
