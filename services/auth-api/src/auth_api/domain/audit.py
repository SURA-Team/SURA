"""Eventos de auditoria estruturados do auth-api."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

# Chaves de metadados que nunca entram em um evento de auditoria (ADR-008),
# comparadas em minusculas.
SENSITIVE_AUDIT_METADATA_KEYS = frozenset(
    {
        "accesstoken",
        "access_token",
        "authorization",
        "cookie",
        "cookies",
        "database_url",
        "headers",
        "jwt_secret",
        "password",
        "passwordhash",
        "password_hash",
        "recoverycode",
        "recovery_code",
        "redis_key",
        "redis_url",
        "refresh_secret",
        "refreshtoken",
        "refresh_token",
        "reset_token",
        "resettoken",
        "reset_token_hash",
        "resettokenhash",
        "token",
        "tokenhash",
        "token_hash",
    }
)


class AuditEventType(str, Enum):
    """Tipos de eventos de seguranca/autenticacao emitidos pelo auth-api."""

    LOGIN_SUCCEEDED = "LoginSucceeded"
    LOGIN_FAILED = "LoginFailed"
    SESSION_CREATED = "SessionCreated"
    SESSION_EXPIRED = "SessionExpired"
    SESSION_LOGGED_OUT = "SessionLoggedOut"
    SESSION_REVOKED = "SessionRevoked"
    SESSION_COMPROMISED = "SessionCompromised"
    DEVICE_REVOKED = "DeviceRevoked"
    USER_SESSIONS_REVOKED = "UserSessionsRevoked"
    TOKEN_REFRESH_SUCCEEDED = "TokenRefreshSucceeded"
    TOKEN_REFRESH_DENIED = "TokenRefreshDenied"
    REFRESH_TOKEN_ROTATED = "RefreshTokenRotated"
    REFRESH_TOKEN_REUSE_DETECTED = "RefreshTokenReuseDetected"
    LOGOUT_SUCCEEDED = "LogoutSucceeded"
    LOGOUT_FAILED = "LogoutFailed"
    ACCESS_TOKEN_VALIDATION_FAILED = "AccessTokenValidationFailed"
    PASSWORD_RESET_REQUESTED = "PasswordResetRequested"
    PASSWORD_RESET_REQUEST_DENIED = "PasswordResetRequestDenied"
    PASSWORD_RESET_TOKEN_CREATED = "PasswordResetTokenCreated"
    PASSWORD_RESET_SUCCEEDED = "PasswordResetSucceeded"
    PASSWORD_RESET_DENIED = "PasswordResetDenied"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria sem tokens, hashes ou credenciais."""

    event_id: str
    # `str` so para ler linhas antigas com tipo removido do catalogo (TASK-AUTH-015).
    event_type: AuditEventType | str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    user_id: str | None = None
    session_id: str | None = None
    refresh_token_id: str | None = None
    reason: str | None = None
    success: bool | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return (
            "AuditEvent("
            f"event_id={self.event_id!r}, "
            f"event_type={self.event_type!r}, "
            f"created_at={self.created_at!r}, "
            f"user_id={self.user_id!r}, "
            f"session_id={self.session_id!r}, "
            f"refresh_token_id={self.refresh_token_id!r}, "
            f"reason={self.reason!r}, "
            f"success={self.success!r}, "
            "metadata=<redacted>"
            ")"
        )

    __str__ = __repr__

