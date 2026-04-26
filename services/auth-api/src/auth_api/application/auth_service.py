"""Serviço mínimo de autenticação para o RF-A01.

Este arquivo concentra a regra de login por e-mail e senha usada nos testes
unitários. A implementação foi mantida propositalmente pequena: ela valida
status do usuário, verifica a senha via `PasswordService` e devolve respostas
padronizadas de sucesso ou erro.
"""

from __future__ import annotations

from typing import Protocol

from auth_api.api.schemas.api_response import ErrorResponse, SuccessResponse
from auth_api.application.password_service import PasswordService
from auth_api.application.response_builder import build_error_response, build_success_response
from auth_api.domain.user import User, UserStatus

AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Não foi possível autenticar com as credenciais informadas."


class UserRepository(Protocol):
    """Contrato mínimo esperado de uma dependência que busca usuários por e-mail."""

    def get_by_email(self, email: str) -> User | None: ...


class TokenService(Protocol):
    """Contrato mínimo esperado de uma dependência que emite tokens."""

    def generate_access_token(self, user: User) -> str: ...

    def generate_refresh_token(self, user: User) -> str: ...


class AuthService:
    """Orquestra o fluxo de autenticação do RF-A01.

    Responsabilidades desta classe:
    - normalizar o e-mail informado no login
    - recuperar o usuário candidato à autenticação
    - validar se o usuário está apto a autenticar
    - validar a senha usando o `PasswordService`
    - retornar resposta padronizada de sucesso ou erro
    """

    def __init__(
        self,
        user_repository: UserRepository,
        password_service: PasswordService,
        token_service: TokenService,
        access_token_expires_in: int = 900,
    ) -> None:
        self._user_repository = user_repository
        self._password_service = password_service
        self._token_service = token_service
        self._access_token_expires_in = access_token_expires_in

    def login(self, email: str, password: str) -> SuccessResponse | ErrorResponse:
        """Executa o login por e-mail e senha.

        Fluxo:
        1. Normaliza o e-mail para evitar diferenças apenas de caixa ou espaços.
        2. Busca o usuário por e-mail.
        3. Interrompe com erro padronizado se o usuário não existir ou não puder
           autenticar por status.
        4. Valida a senha usando o hash persistido.
        5. Em caso de sucesso, emite tokens e devolve a resposta padronizada.

        A resposta de erro é neutra e reaproveitada em todas as falhas cobertas
        pelo RF-A01, mantendo o contrato uniforme e evitando detalhamento
        excessivo para o consumidor.
        """

        # A normalização mantém a busca previsível mesmo quando o input vem com
        # espaços extras ou caixa diferente.
        normalized_email = email.strip().lower()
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
        """Cria a resposta neutra de falha de autenticação do RF-A01."""

        return build_error_response(
            code=AUTH_LOGIN_FAILED_CODE,
            message=AUTH_LOGIN_FAILED_MESSAGE,
        )
