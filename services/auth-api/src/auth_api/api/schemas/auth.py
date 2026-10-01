"""Schemas HTTP de autenticacao."""

from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_core import PydanticCustomError

from auth_api.application.password_service import (
    PasswordPolicyError,
    PasswordTooLongError,
    validate_new_password,
    validate_password_length,
)

from auth_api.domain.device import DEVICE_IDENTIFIER_MAX_LENGTH

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_EMAIL_MAX_LENGTH = 254


def _normalize_and_validate_email(value: str) -> str:
    """Normaliza (strip/lower) e valida o formato real de um e-mail."""

    normalized = value.strip().lower()

    if not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Email deve ter um formato valido.")

    return normalized


class LoginRequest(BaseModel):
    """Payload de login no contrato HTTP.

    Os campos seguem o camelCase do contrato (ADR-010), antecipado nesta rota pela
    TASK-AUTH-016. deviceIdentifier e obrigatorio e opaco (ADR-005); o limite de
    tamanho e tecnico, porque o contrato ainda nao define maxLength.

    Quando deviceIdentifier falta ou e invalido, a resposta ainda e HTTP 422, o padrao do
    FastAPI. O ADR-011 exige HTTP 400 com VALIDATION_ERROR, mas essa conversao e feita por
    um tratamento global de validacao, que vale para todas as rotas e e escopo da
    TASK-AUTH-025. Ela nao foi antecipada aqui para nao deixar o login com um formato de
    erro diferente das demais rotas.
    """

    model_config = ConfigDict(extra="forbid")

    email: str = Field(min_length=1)
    password: str = Field(
        min_length=1,
        max_length=72,
        description="Limite efetivo de 72 bytes apos codificacao UTF-8.",
    )
    deviceIdentifier: str = Field(min_length=1, max_length=DEVICE_IDENTIFIER_MAX_LENGTH)
      
    @field_validator("Password")
    @classmethod
    def _validar_limite_da_senha(cls, value: str) -> str:
        try:
            validate_password_length(value)
        except PasswordTooLongError as exc:
            raise PydanticCustomError("password_too_long", str(exc)) from exc
        return value


class RefreshTokenRequest(BaseModel):
    """Payload de renovacao no contrato HTTP (RefreshTokenRequest, em camelCase).

    TASK-AUTH-016 antecipa o camelCase deste corpo, conforme o ADR-010.
    """

    refreshToken: str = Field(min_length=1)


class ConfirmActivityRequest(BaseModel):
    """Payload legado da confirmacao de atividade, ainda em PascalCase.

    A rota nao consta do contrato: a sessao deslizante da TASK-AUTH-015 a substitui.
    Por isso, o corpo nao foi migrado para camelCase na TASK-AUTH-016.
    """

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

    id: str
    email: str


class AuthTokenResponse(BaseModel):
    """Resposta HTTP de login e refresh.

    Os campos de token ja seguem o camelCase do contrato (TASK-AUTH-016); os campos
    de janela de sessao mudam na TASK-AUTH-015.
    """

    accessToken: str
    refreshToken: str
    tokenType: str
    expiresIn: int
    refreshExpiresIn: int
    SessionExpiresAt: str
    SessionExpiresIn: int
    ActivityPromptAfter: int
    RequiresActivityConfirmation: bool
    user: AuthUserResponse | None = None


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

    model_config = ConfigDict(extra="forbid")

    ResetToken: str = Field(min_length=1, max_length=256)
    NewPassword: str = Field(
        min_length=8,
        max_length=72,
        description="Minimo de 8 caracteres, quatro classes e maximo de 72 bytes em UTF-8.",
    )

    @field_validator("NewPassword")
    @classmethod
    def _validar_senha_nova(cls, value: str) -> str:
        try:
            validate_new_password(value)
        except (PasswordTooLongError, PasswordPolicyError) as exc:
            raise PydanticCustomError("password_policy", str(exc)) from exc
        return value


class PasswordResetResponse(BaseModel):
    """Resposta HTTP de POST /auth/password/reset."""

    Message: str
