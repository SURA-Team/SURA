"""Schemas HTTP de autenticacao."""

from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Payload de login no contrato HTTP."""

    Email: str = Field(min_length=1)
    Password: str = Field(min_length=1)


class RefreshTokenRequest(BaseModel):
    """Payload para fluxos baseados no refresh token atual."""

    RefreshToken: str = Field(min_length=1)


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
