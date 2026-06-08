"""Schemas HTTP de autenticacao."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field, field_validator

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_EMAIL_MAX_LENGTH = 254


def _normalize_and_validate_email(value: str) -> str:
    """Normaliza (strip/lower) e valida o formato real de um e-mail."""

    normalized = value.strip().lower()

    if not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Email deve ter um formato valido.")

    return normalized


class LoginRequest(BaseModel):
    """Payload de login no contrato HTTP."""

    Email: str = Field(min_length=1)
    Password: str = Field(min_length=1)


class RefreshTokenRequest(BaseModel):
    """Payload para fluxos baseados no refresh token atual."""

    RefreshToken: str = Field(min_length=1)


class PasswordForgotRequest(BaseModel):
    """Payload para solicitar reset de senha sem autenticacao."""

    Email: str = Field(min_length=1, max_length=_EMAIL_MAX_LENGTH)

    @field_validator("Email")
    @classmethod
    def _validar_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class AuthUserResponse(BaseModel):
    """Usuario retornado no login."""

    Id: str
    Email: str


class AuthTokenResponse(BaseModel):
    """Resposta HTTP de login e refresh."""

    AccessToken: str
    RefreshToken: str
    TokenType: str
    ExpiresIn: int
    RefreshExpiresIn: int
    SessionExpiresAt: str
    SessionExpiresIn: int
    ActivityPromptAfter: int
    RequiresActivityConfirmation: bool
    User: AuthUserResponse | None = None


class SessionActivityResponse(BaseModel):
    """Resposta HTTP da confirmacao de atividade."""

    SessionExpiresAt: str
    SessionExpiresIn: int
    ActivityPromptAfter: int
    RequiresActivityConfirmation: bool


class CurrentUserUserData(BaseModel):
    """Usuario autenticado exposto por GET /auth/me."""

    Id: str
    Roles: list[str]


class CurrentUserSessionData(BaseModel):
    """Dados publicos da sessao autenticada."""

    SessionId: str
    SessionExpiresAt: str
    SessionExpiresIn: int
    ActivityPromptAfter: int
    RequiresActivityConfirmation: bool


class CurrentUserResponse(BaseModel):
    """Resposta HTTP de GET /auth/me."""

    User: CurrentUserUserData
    Session: CurrentUserSessionData


class LogoutResponse(BaseModel):
    """Resposta HTTP de POST /auth/logout."""

    LoggedOut: bool
    SessionId: str


class PasswordForgotResponse(BaseModel):
    """Resposta HTTP generica de POST /auth/password/forgot."""

    Message: str


class PasswordResetRequest(BaseModel):
    """Payload para confirmar reset de senha com token recebido por e-mail."""

    ResetToken: str = Field(min_length=1, max_length=256)
    NewPassword: str = Field(min_length=8, max_length=128)


class PasswordResetResponse(BaseModel):
    """Resposta HTTP de POST /auth/password/reset."""

    Message: str
