"""Schemas HTTP de autenticacao."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

from auth_api.api.validation import PASSWORD_RULE_ERROR_TYPE
from auth_api.application.password_service import (
    MAX_PASSWORD_BYTES,
    MIN_PASSWORD_CHARACTERS,
    PasswordPolicyError,
    PasswordTooLongError,
    validate_new_password,
    validate_password_length,
)
from auth_api.domain.device import DEVICE_IDENTIFIER_MAX_LENGTH
from auth_api.domain.temporary_password import TemporaryPasswordPurpose

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_EMAIL_MAX_LENGTH = 254


def _normalize_and_validate_email(value: str) -> str:
    """Normaliza (strip/lower) e valida o formato real de um e-mail."""

    normalized = value.strip().lower()

    if not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Email deve ter um formato valido.")

    return normalized


def _apply_password_rule(value: Any, rule: Callable[[str], None]) -> Any:
    """Aplica a regra de senha antes das restricoes do campo (TASK-AUTH-017).

    Roda antes de `min_length` e `max_length` para que a resposta indique a regra nao
    atendida (ADR-006). A mensagem e fixa e nunca contem a senha recebida (ADR-011).
    Valor que nao e texto segue para a validacao de tipo do proprio campo.
    """

    if not isinstance(value, str):
        return value

    try:
        rule(value)
    except (PasswordTooLongError, PasswordPolicyError) as exc:
        raise PydanticCustomError(PASSWORD_RULE_ERROR_TYPE, str(exc)) from exc

    return value


class StrictRequestModel(BaseModel):
    """Base dos corpos de requisicao: so as chaves camelCase do contrato (ADR-010).

    Os campos ja sao declarados em camelCase, e qualquer chave nao declarada e recusada
    (ADR-011), para que uma chave no formato antigo (`Email`, `ResetToken`) nunca seja
    aceita em silencio (TASK-AUTH-023). A falha de validacao responde HTTP 400 com
    VALIDATION_ERROR pelo handler global de `auth_api.api.validation` (TASK-AUTH-025).
    """

    model_config = ConfigDict(extra="forbid")


class LoginRequest(StrictRequestModel):
    """Payload de login no contrato HTTP.

    deviceIdentifier e obrigatorio e opaco (ADR-005); o limite de tamanho e tecnico,
    porque o contrato ainda nao define maxLength. A senha so passa pelo limite de bytes,
    sem a politica de composicao, para preservar senhas anteriores a ela (ADR-006).
    """

    email: str = Field(min_length=1)
    password: str = Field(
        min_length=1,
        max_length=MAX_PASSWORD_BYTES,
        description="Limite efetivo de 72 bytes apos codificacao UTF-8.",
    )
    deviceIdentifier: str = Field(min_length=1, max_length=DEVICE_IDENTIFIER_MAX_LENGTH)

    @field_validator("password", mode="before")
    @classmethod
    def _validar_limite_da_senha(cls, value: Any) -> Any:
        return _apply_password_rule(value, validate_password_length)


class RefreshTokenRequest(StrictRequestModel):
    """Payload de renovacao no contrato HTTP (RefreshTokenRequest)."""

    refreshToken: str = Field(min_length=1)


class PasswordForgotRequest(StrictRequestModel):
    """Payload para solicitar reset de senha sem autenticacao (ForgotPasswordRequest)."""

    email: str = Field(min_length=1, max_length=_EMAIL_MAX_LENGTH)

    @field_validator("email")
    @classmethod
    def _validar_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class AuthUserResponse(BaseModel):
    """Esquema `User` do contrato, o mesmo no login e em /auth/me (ADR-013, TASK-AUTH-026).

    `roles` sao os codigos dos perfis do access token emitido: lista aberta, em minusculas
    e nunca vazia (RN-AUTH-12).
    """

    id: str
    email: str
    roles: list[str] = Field(min_length=1)


class AuthTokenResponse(BaseModel):
    """Resposta HTTP de login e refresh."""

    accessToken: str
    refreshToken: str
    tokenType: str
    expiresIn: int
    refreshExpiresIn: int
    passwordChangeRequired: bool
    sessionInactivityTimeout: int
    sessionAbsoluteTimeout: int
    user: AuthUserResponse | None = None


class CurrentUserUserData(AuthUserResponse):
    """Usuario autenticado exposto por GET /api/v1/auth/me: o mesmo `User` do login (ADR-013)."""


class CurrentUserSessionData(BaseModel):
    """Dados publicos da sessao."""

    sessionId: str
    sessionInactivityTimeout: int
    sessionAbsoluteTimeout: int


class CurrentUserResponse(BaseModel):
    """Resposta HTTP de GET /api/v1/auth/me."""

    user: CurrentUserUserData
    session: CurrentUserSessionData


class LogoutResponse(BaseModel):
    """Resposta HTTP de POST /api/v1/auth/logout."""

    loggedOut: bool
    sessionId: str


class PasswordForgotResponse(BaseModel):
    """Resposta HTTP generica de POST /api/v1/auth/password/forgot."""

    message: str


class VerifyPasswordCodeRequest(StrictRequestModel):
    """Payload de `verifyPasswordCode`: e-mail e codigo de seis digitos (TASK-AUTH-027)."""

    email: str = Field(min_length=1, max_length=_EMAIL_MAX_LENGTH)
    code: str = Field(pattern=r"^[0-9]{6}$")

    @field_validator("email")
    @classmethod
    def _validar_email(cls, value: str) -> str:
        return _normalize_and_validate_email(value)


class VerifyPasswordCodeResponse(BaseModel):
    """Resposta HTTP de POST /api/v1/auth/password/verify-code."""

    resetToken: str
    expiresIn: int


class ResetPasswordRequest(StrictRequestModel):
    """Payload de `resetPassword`: o `resetToken` emitido por `verifyPasswordCode`."""

    resetToken: str = Field(min_length=1, max_length=256)
    newPassword: str = Field(
        min_length=MIN_PASSWORD_CHARACTERS,
        max_length=MAX_PASSWORD_BYTES,
        description="Minimo de 8 caracteres, quatro classes e maximo de 72 bytes em UTF-8.",
    )

    @field_validator("newPassword", mode="before")
    @classmethod
    def _validar_senha_nova(cls, value: Any) -> Any:
        return _apply_password_rule(value, validate_new_password)


class PasswordResetResponse(BaseModel):
    """Resposta HTTP de POST /api/v1/auth/password/reset."""

    message: str


class ChangePasswordRequest(StrictRequestModel):
    """Corpo de `changePassword` (TASK-AUTH-039).

    As duas senhas tem no maximo 72 bytes em UTF-8, sem truncagem; so a nova passa pela
    politica do ADR-006. A falha responde HTTP 400 `VALIDATION_ERROR` com o campo e a
    regra nao atendida, nunca com o valor (TASK-AUTH-017).
    """

    currentPassword: str = Field(min_length=1, max_length=MAX_PASSWORD_BYTES)
    newPassword: str = Field(
        min_length=MIN_PASSWORD_CHARACTERS,
        max_length=MAX_PASSWORD_BYTES,
    )

    @field_validator("currentPassword", mode="before")
    @classmethod
    def _validar_senha_atual(cls, value: Any) -> Any:
        return _apply_password_rule(value, validate_password_length)

    @field_validator("newPassword", mode="before")
    @classmethod
    def _validar_senha_nova(cls, value: Any) -> Any:
        return _apply_password_rule(value, validate_new_password)


class TemporaryPasswordIssueRequest(StrictRequestModel):
    """Corpo opcional de `issueTemporaryPassword` (`TemporaryPasswordIssueInput`, ADR-056)."""

    purpose: TemporaryPasswordPurpose = TemporaryPasswordPurpose.INVITATION


class AuthorizationCacheInvalidationRequest(StrictRequestModel):
    """Corpo de `invalidateAuthorizationCache` (TASK-AUTH-018).

    Informa `userIds` ou `all`, nunca os dois. Campos desconhecidos sao recusados.
    """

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


# Formato do identificador de servico no contrato (`ServiceTokenRequest`). O cadastro
# (enum `ServiceIdentifier`) nao e conferido aqui, e sim no caso de uso, depois das
# credenciais (pesquisa da SPEC-004, R1).
_SERVICE_IDENTIFIER_PATTERN = r"^[a-z][a-z0-9-]*$"


class ServiceTokenRequest(StrictRequestModel):
    """Corpo de `issueServiceToken` (ADR-031, SPEC-004). Campos a mais sao recusados."""

    serviceId: str = Field(min_length=1, max_length=64, pattern=_SERVICE_IDENTIFIER_PATTERN)
    serviceSecret: str = Field(min_length=32, max_length=256, repr=False)
    audience: str = Field(min_length=1, max_length=64, pattern=_SERVICE_IDENTIFIER_PATTERN)
