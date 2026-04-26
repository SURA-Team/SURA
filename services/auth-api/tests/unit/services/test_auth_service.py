"""Testes unitários do fluxo de autenticação do RF-A01.

Este arquivo cobre o caso feliz e os cenários críticos de erro exigidos pela
tarefa. Os testes usam mocks apenas nas dependências externas do serviço de
autenticação, mantendo a validação de senha real via `PasswordService`.
"""

from __future__ import annotations

from unittest.mock import Mock

from auth_api.application.auth_service import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)
from auth_api.application.password_service import PasswordService
from auth_api.domain.user import User, UserStatus


def build_active_user(password_service: PasswordService) -> User:
    """Cria um usuário ativo com hash real para os testes de autenticação.

    O helper evita repetição e garante que o fluxo de login exercite a
    verificação de senha com um hash válido.
    """

    return User(
        user_id="user-001",
        email="user@sura.com",
        password_hash=password_service.hash_password("Sura@123"),
        status=UserStatus.ACTIVE,
    )


def assert_standard_login_error(response: dict[str, object]) -> None:
    """Centraliza a asserção do contrato padronizado de erro."""

    assert response == {
        "success": False,
        "error": {
            "code": AUTH_LOGIN_FAILED_CODE,
            "message": AUTH_LOGIN_FAILED_MESSAGE,
            "details": {},
        },
    }


class TestAuthServiceLoginSuccess:
    """Agrupa o cenário de autenticação bem-sucedida."""

    def test_login_returns_standard_success_response_for_a_valid_email_and_password(self) -> None:
        """Valida o caso feliz com usuário ativo, senha correta e emissão de tokens."""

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
    """Agrupa os cenários de falha críticos previstos no RF-A01."""

    def test_login_returns_standard_error_when_password_is_invalid(self) -> None:
        """Garante que senha incorreta não gera tokens e retorna erro neutro."""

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
        """Garante que usuário inativo não autentica mesmo com senha válida."""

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
        """Garante que usuário bloqueado não autentica mesmo com senha válida."""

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
