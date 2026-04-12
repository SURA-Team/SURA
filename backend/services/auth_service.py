from __future__ import annotations

from typing import Protocol

from backend.model.api_response import ErrorResponse, SuccessResponse
from backend.model.user import User, UserStatus
from backend.services.password_service import PasswordService
from backend.services.response_builder import build_error_response, build_success_response

AUTH_LOGIN_FAILED_CODE = "AUTH_LOGIN_FAILED"
AUTH_LOGIN_FAILED_MESSAGE = "Não foi possível autenticar com as credenciais informadas."


class UserRepository(Protocol):
    def get_by_email(self, email: str) -> User | None: ...


class TokenService(Protocol):
    def generate_access_token(self, user: User) -> str: ...

    def generate_refresh_token(self, user: User) -> str: ...


class AuthService:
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
        return build_error_response(
            code=AUTH_LOGIN_FAILED_CODE,
            message=AUTH_LOGIN_FAILED_MESSAGE,
        )
