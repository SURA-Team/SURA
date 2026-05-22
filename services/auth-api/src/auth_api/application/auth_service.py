"""Caso de uso de autenticacao dos fluxos de login e refresh.

O caminho canonico do monorepo passa a ser `services/auth-api`. A implementacao
abaixo replica o comportamento esperado sem depender do pacote legado em
`backend/auth`, mantendo o servico testavel de forma isolada.
"""

from __future__ import annotations

from typing import Protocol

from auth_api.application.password_service import PasswordService
from auth_api.domain.user import User, UserStatus
from auth_api.settings import AuthSettings, load_auth_settings
from sura_common.responses import (
    ErrorResponse,
    SuccessResponse,
    build_error_response,
    build_success_response,
)

AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Nao foi possivel autenticar com as credenciais informadas."
AUTH_REFRESH_FAILED_CODE = "AUTH_REFRESH_FAILED"
AUTH_REFRESH_FAILED_MESSAGE = "Nao foi possivel renovar a sessao com o token informado."


class UserRepository(Protocol):
    """Contrato minimo esperado de uma dependencia que busca usuarios por e-mail."""

    def get_by_email(self, email: str) -> User | None: ...


class TokenService(Protocol):
    """Contrato minimo esperado de uma dependencia que emite e valida tokens."""

    def generate_access_token(self, user: User) -> str: ...

    def generate_refresh_token(self, user: User) -> str: ...

    def validate_refresh_token(self, refresh_token: str) -> User | None: ...


class AuthService:
    """Orquestra os fluxos de login e refresh do modulo de autenticacao."""

    def __init__(
        self,
        user_repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService,
        access_token_expires_in: int | None = None,
        settings: AuthSettings | None = None,
    ) -> None:
        auth_settings = settings or load_auth_settings()

        self._user_repository = user_repository
        self._password_service = password_service
        self._token_service = token_service
        self._access_token_expires_in = access_token_expires_in or auth_settings.access_token_ttl_seconds

    def login(self, email: str, password: str) -> SuccessResponse | ErrorResponse:
        """Executa o login preservando resposta neutra em falhas."""

        normalized_email = email.strip().lower()

        if not normalized_email:
            return self._build_login_failed_response()

        if not password or password.isspace():
            return self._build_login_failed_response()

        user = self._user_repository.get_by_email(normalized_email)

        if user is None:
            return self._build_login_failed_response()

        if user.status != UserStatus.ACTIVE:
            return self._build_login_failed_response()

        if not self._password_service.verify_password(password, user.password_hash):
            return self._build_login_failed_response()

        return self._build_success_token_response(user)

    def refresh(self, refresh_token: str) -> SuccessResponse | ErrorResponse:
        """Renova os tokens a partir de um refresh token valido."""

        normalized_refresh_token = refresh_token.strip()

        if not normalized_refresh_token:
            return self._build_refresh_failed_response()

        try:
            user = self._token_service.validate_refresh_token(normalized_refresh_token)
        except ValueError:
            return self._build_refresh_failed_response()

        if user is None:
            return self._build_refresh_failed_response()

        if user.status != UserStatus.ACTIVE:
            return self._build_refresh_failed_response()

        return self._build_success_token_response(user)

    def _build_success_token_response(self, user: User) -> SuccessResponse:
        """Centraliza o payload padrao de sucesso para emissao de tokens."""

        return build_success_response(
            {
                "access_token": self._token_service.generate_access_token(user),
                "refresh_token": self._token_service.generate_refresh_token(user),
                "token_type": "Bearer",
                "expires_in": self._access_token_expires_in,
                "user": {
                    "id": user.user_id,
                    "email": user.email,
                },
            }
        )

    def _build_login_failed_response(self) -> ErrorResponse:
        """Cria a resposta neutra de falha de autenticacao do RF-A01."""

        return build_error_response(
            code=AUTH_LOGIN_FAILED_CODE,
            message=AUTH_LOGIN_FAILED_MESSAGE,
        )

    def _build_refresh_failed_response(self) -> ErrorResponse:
        """Cria a resposta neutra de falha de refresh do RF-A04."""

        return build_error_response(
            code=AUTH_REFRESH_FAILED_CODE,
            message=AUTH_REFRESH_FAILED_MESSAGE,
        )
