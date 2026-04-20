"""Caso de uso de autenticacao dos fluxos de login e refresh.

Este arquivo representa a camada de aplicacao do microsservico `auth`.
Ele orquestra os fluxos principais sem conhecer detalhes concretos de
repositorio, hashing ou emissao/validacao de token, delegando esses pontos
as portas.
"""

from __future__ import annotations

from backend.auth.application.ports.password_service import PasswordServicePort
from backend.auth.application.ports.token_service import TokenServicePort
from backend.auth.application.ports.user_repository import UserRepositoryPort
from backend.auth.domain.entities.user import User
from backend.auth.domain.entities.user import UserStatus
from backend.auth.domain.value_objects.api_response import ErrorResponse, SuccessResponse
from backend.services.response_builder import build_error_response, build_success_response

AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Nao foi possivel autenticar com as credenciais informadas."
AUTH_REFRESH_FAILED_CODE = "AUTH_REFRESH_FAILED"
AUTH_REFRESH_FAILED_MESSAGE = "Nao foi possivel renovar a sessao com o token informado."


class AuthService:
    """Orquestra os fluxos de login e refresh do modulo auth.

    Fluxo principal de login:
    1. normaliza o e-mail recebido;
    2. consulta o usuario por meio da porta de repositorio;
    3. rejeita usuario inexistente, inativo ou bloqueado;
    4. valida a senha com a porta de criptografia;
    5. emite tokens e monta a resposta padronizada de sucesso.

    Fluxo principal de refresh:
    1. valida se o refresh token foi informado;
    2. delega a validacao do token a porta de token;
    3. rejeita token invalido, expirado ou usuario nao elegivel;
    4. emite novo access token e refresh token.
    """

    def __init__(
        self,
        user_repository: UserRepositoryPort,
        password_service: PasswordServicePort,
        token_service: TokenServicePort,
        access_token_expires_in: int = 900,
    ) -> None:
        self._user_repository = user_repository
        self._password_service = password_service
        self._token_service = token_service
        self._access_token_expires_in = access_token_expires_in

    def login(self, email: str, password: str) -> SuccessResponse | ErrorResponse:
        """Executa o login preservando resposta neutra em falhas."""

        # A normalizacao evita diferenca de comportamento por caixa ou espacos
        # extras no identificador informado pelo usuario.
        normalized_email = email.strip().lower()

        # O caso de uso trata payloads vazios como falha neutra para evitar
        # consultas desnecessarias ao repositorio e manter o contrato estavel.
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

        # O token pode chegar com espacos acidentais do consumidor, entao o
        # caso de uso remove esse ruido antes de delegar a validacao.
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
        """Centraliza o payload padronizado de sucesso para emissao de tokens."""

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
        """Centraliza a resposta padronizada de erro do fluxo de login."""

        return build_error_response(
            code=AUTH_LOGIN_FAILED_CODE,
            message=AUTH_LOGIN_FAILED_MESSAGE,
        )

    def _build_refresh_failed_response(self) -> ErrorResponse:
        """Centraliza a resposta padronizada de erro do fluxo de refresh."""

        return build_error_response(
            code=AUTH_REFRESH_FAILED_CODE,
            message=AUTH_REFRESH_FAILED_MESSAGE,
        )
