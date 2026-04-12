from __future__ import annotations

from unittest.mock import Mock

from backend.model.user import User, UserStatus
from backend.services.auth_service import AuthService
from backend.services.password_service import PasswordService


class TestAuthServiceLoginSuccess:
    def test_login_returns_standard_success_response_for_a_valid_email_and_password(self) -> None:
        password_service = PasswordService()
        user_repository = Mock()
        token_service = Mock()

        active_user = User(
            user_id="user-001",
            email="user@sura.com",
            password_hash=password_service.hash_password("Sura@123"),
            status=UserStatus.ACTIVE,
        )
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
