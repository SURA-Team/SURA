"""Caso de uso de autenticação do RF-A01.

Este arquivo representa a camada de aplicação do microsserviço `auth`.
Ele orquestra o fluxo principal de login sem conhecer detalhes concretos de
repositório, hashing ou emissão de token, delegando esses pontos às portas.
"""

from __future__ import annotations

from backend.auth.application.ports.password_service import PasswordServicePort
from backend.auth.application.ports.token_service import TokenServicePort
from backend.auth.application.ports.user_repository import UserRepositoryPort
from backend.auth.domain.entities.user import UserStatus
from backend.auth.domain.value_objects.api_response import ErrorResponse, SuccessResponse
from backend.services.response_builder import build_error_response, build_success_response

AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Não foi possível autenticar com as credenciais informadas."


class AuthService:
    """Orquestra o fluxo de login por e-mail e senha.

    Fluxo principal:
    1. normaliza o e-mail recebido;
    2. consulta o usuário por meio da porta de repositório;
    3. rejeita usuário inexistente, inativo ou bloqueado;
    4. valida a senha com a porta de criptografia;
    5. emite tokens e monta a resposta padronizada de sucesso.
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
        """Executa o login do RF-A01 preservando resposta neutra em falhas."""

        # A normalização evita diferença de comportamento por caixa ou espaços
        # extras no identificador informado pelo usuário.
        normalized_email = email.strip().lower()

        # O caso de uso trata payloads vazios como falha neutra para evitar
        # consultas desnecessárias ao repositório e manter o contrato estável.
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
