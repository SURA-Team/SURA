"""Schemas HTTP de autenticacao."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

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

    email: str = Field(min_length=1)
    password: str = Field(min_length=1)
    deviceIdentifier: str = Field(min_length=1, max_length=DEVICE_IDENTIFIER_MAX_LENGTH)


class RefreshTokenRequest(BaseModel):
    """Payload de renovacao no contrato HTTP (RefreshTokenRequest, em camelCase).

    TASK-AUTH-016 antecipa o camelCase deste corpo, conforme o ADR-010.
    """

    refreshToken: str = Field(min_length=1)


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
    """Resposta HTTP de login e refresh, em camelCase (TASK-AUTH-015 e TASK-AUTH-016)."""

    accessToken: str
    refreshToken: str
    tokenType: str
    expiresIn: int
    refreshExpiresIn: int
    sessionInactivityTimeout: int
    sessionAbsoluteTimeout: int
    user: AuthUserResponse | None = None


class CurrentUserUserData(BaseModel):
    """Usuario autenticado exposto por GET /auth/me."""

    Id: str
    Roles: list[str]


class CurrentUserSessionData(BaseModel):
    """Dados publicos da sessao; `SessionId` segue em PascalCase ate a TASK-AUTH-023."""

    SessionId: str
    sessionInactivityTimeout: int
    sessionAbsoluteTimeout: int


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

class AuthorizationCacheInvalidationRequest(BaseModel):
    """Corpo de `invalidateAuthorizationCache` (TASK-AUTH-018).

    Informa `userIds` ou `all`, nunca os dois. Campos desconhecidos sao recusados. Como
    nas demais rotas, a falha de validacao ainda responde HTTP 422 ate a TASK-AUTH-025.
    """

    model_config = ConfigDict(extra="forbid")

    userIds: list[str] | None = Field(default=None, min_length=1, max_length=1000)
    all: Literal[True] | None = None

    @field_validator("userIds")
    @classmethod
    def _validate_user_ids(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None

        if any(not user_id for user_id in value):
            raise ValueError("userIds nao aceita identificador vazio.")

        if len(set(value)) != len(value):
            raise ValueError("userIds nao aceita identificador repetido.")

        return value

    @model_validator(mode="after")
    def _exactly_one_target(self) -> AuthorizationCacheInvalidationRequest:
        if (self.userIds is None) == (self.all is None):
            raise ValueError("Informe userIds ou all, nunca os dois.")

        return self
