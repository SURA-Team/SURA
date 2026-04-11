from __future__ import annotations

from unittest.mock import Mock

import pytest

from backend.model.user import User, UserStatus
from backend.services.auth_service import (
    AUTH_LOGIN_FAILED_CODE,
    AUTH_LOGIN_FAILED_MESSAGE,
    AuthService,
)


@pytest.fixture
def active_user() -> User:
    return User(
        user_id="user-001",
        email="user@sura.com",
        password_hash="persisted-password-hash",
        status=UserStatus.ACTIVE,
    )


@pytest.fixture
def auth_dependencies() -> tuple[AuthService, Mock, Mock, Mock]:
    user_repository = Mock()
    password_service = Mock()
    token_service = Mock()

    auth_service = AuthService(
        user_repository=user_repository,
        password_service=password_service,
        token_service=token_service,
    )

    return auth_service, user_repository, password_service, token_service


def assert_standard_login_error(response: dict[str, object]) -> None:
    assert response == {
        "success": False,
        "error": {
            "code": AUTH_LOGIN_FAILED_CODE,
            "message": AUTH_LOGIN_FAILED_MESSAGE,
            "details": {},
        },
    }


class TestAuthServiceLogin:
    def test_login_returns_success_response_when_credentials_are_valid(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
        active_user: User,
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = True
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        response = auth_service.login(email="  USER@SURA.COM  ", password="plain-password")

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
        password_service.verify_password.assert_called_once_with(
            "plain-password",
            active_user.password_hash,
        )
        token_service.generate_access_token.assert_called_once_with(active_user)
        token_service.generate_refresh_token.assert_called_once_with(active_user)

    def test_login_returns_standard_error_when_password_is_invalid(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
        active_user: User,
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = False

        response = auth_service.login(email=active_user.email, password="wrong-password")

        assert_standard_login_error(response)
        password_service.verify_password.assert_called_once_with(
            "wrong-password",
            active_user.password_hash,
        )
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_inactive(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
        active_user: User,
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = User(
            user_id=active_user.user_id,
            email=active_user.email,
            password_hash=active_user.password_hash,
            status=UserStatus.INACTIVE,
        )

        response = auth_service.login(email=active_user.email, password="plain-password")

        assert_standard_login_error(response)
        password_service.verify_password.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_returns_standard_error_when_user_is_blocked(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
        active_user: User,
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = User(
            user_id=active_user.user_id,
            email=active_user.email,
            password_hash=active_user.password_hash,
            status=UserStatus.BLOCKED,
        )

        response = auth_service.login(email=active_user.email, password="plain-password")

        assert_standard_login_error(response)
        password_service.verify_password.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()

    def test_login_validates_password_using_the_persisted_hash(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
        active_user: User,
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = active_user
        password_service.verify_password.return_value = True
        token_service.generate_access_token.return_value = "access-token"
        token_service.generate_refresh_token.return_value = "refresh-token"

        auth_service.login(email=active_user.email, password="plain-password")

        password_service.verify_password.assert_called_once_with(
            "plain-password",
            "persisted-password-hash",
        )

    def test_login_returns_standard_error_when_user_is_not_found(
        self,
        auth_dependencies: tuple[AuthService, Mock, Mock, Mock],
    ) -> None:
        auth_service, user_repository, password_service, token_service = auth_dependencies
        user_repository.get_by_email.return_value = None

        response = auth_service.login(email="missing@sura.com", password="plain-password")

        assert_standard_login_error(response)
        password_service.verify_password.assert_not_called()
        token_service.generate_access_token.assert_not_called()
        token_service.generate_refresh_token.assert_not_called()
