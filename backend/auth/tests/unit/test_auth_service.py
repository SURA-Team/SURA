"""Testes unitarios do fluxo de autenticacao do RF-A01.

Este arquivo cobre o caso feliz e os cenarios criticos de erro do login por
e-mail e senha. O foco permanece em regra de negocio: o repositório de usuario
e a emissao de tokens sao mockados, enquanto a verificacao de senha usa o
`PasswordService` real para exercitar o hash de ponta a ponta.
"""

from __future__ import annotations

from unittest.mock import Mock

from backend.auth.application.services import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)
from backend.auth.domain.entities import User, UserStatus
from backend.auth.infrastructure.security import PasswordService


def build_active_user(password_service: PasswordService) -> User:
    """Cria um usuario ativo com hash real para os cenarios de autenticacao.

    O helper evita repeticao e garante que o fluxo de login exercite a mesma
    verificacao de senha usada na implementacao do serviço.
    """

    return User(
        user_id="user-001",
        email="user@sura.com",
        password_hash=password_service.hash_password("Sura@123"),
        status=UserStatus.ACTIVE,
    )


def assert_standard_login_error(response: dict[str, object]) -> None:
    """Centraliza a validacao do contrato padronizado de erro."""

    assert response == {
        "success": False,
        "error": {
            "code": AUTH_LOGIN_FAILED_CODE,
            "message": AUTH_LOGIN_FAILED_MESSAGE,
            "details": {},
        },
    }


class TestAuthServiceLoginSuccess:
    """Agrupa o cenario de autenticacao bem-sucedida.

    Esta classe protege o caso feliz do RF-A01: usuario ativo, senha correta,
    emissao de tokens e retorno padronizado de sucesso.
    """

    def test_login_returns_standard_success_response_for_a_valid_email_and_password(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        response = auth_service.login(email="  USER@SURA.COM  ", password="Sura@123")

        assert response == {
            "success": True,
            "data": {
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "token_type": "Bearer",
                "expires_in": 900,
                "user": {
                    "id": "user-001",
                    "email": "user@sura.com",
                },
            },
        }
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_called_once_with(active_user)
        token_service.generate_refresh_token.assert_called_once_with(active_user)


class TestAuthServiceLoginErrors:
    """Agrupa os cenarios de falha criticos previstos no RF-A01.

    Os testes desta classe garantem que o servico rejeita entradas invalidas sem
    emitir tokens e mantendo a mesma resposta neutra de erro.
    """

    def test_login_returns_standard_error_when_password_is_invalid(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        active_user = build_active_user(password_service)
        user_repository.get_by_email.return_value = active_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        response = auth_service.login(email=active_user.email, password="SenhaErrada@123")

        assert_standard_login_error(response)
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_inactive(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        inactive_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash=password_service.hash_password("Sura@123"),
            status=UserStatus.INACTIVE,
        )
        user_repository.get_by_email.return_value = inactive_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        response = auth_service.login(email=inactive_user.email, password="Sura@123")

        assert_standard_login_error(response)
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_blocked(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        blocked_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash=password_service.hash_password("Sura@123"),
            status=UserStatus.BLOCKED,
        )
        user_repository.get_by_email.return_value = blocked_user

        auth_service = AuthService(
            user_repository=user_repository,
            password_service=password_service,
            token_service=token_service,
        )

        response = auth_service.login(email=blocked_user.email, password="Sura@123")

        assert_standard_login_error(response)
        user_repository.get_by_email.assert_called_once_with("user@sura.com")
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()
