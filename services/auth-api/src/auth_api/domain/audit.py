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
        "code",
        "codehash",
        "code_hash",
        "cookie",
        "cookies",
        "database_url",
        "headers",
        "jwt_secret",
        "jwt_private_key",
        "private_key",
        "privatekey",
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
        "resetcode",
        "reset_code",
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
    """Tipos de eventos de seguranca/autenticacao emitidos pelo auth-api.

    Nomes em camelCase desde a TASK-AUTH-023 (ADR-010), sem renomear conceitos. Eventos
    gravados antes disso mantem o nome em PascalCase e sao lidos como `str`.
    """

    LOGIN_SUCCEEDED = "loginSucceeded"
    LOGIN_FAILED = "loginFailed"
    SESSION_CREATED = "sessionCreated"
    SESSION_EXPIRED = "sessionExpired"
    SESSION_LOGGED_OUT = "sessionLoggedOut"
    SESSION_REVOKED = "sessionRevoked"
    SESSION_COMPROMISED = "sessionCompromised"
    DEVICE_REVOKED = "deviceRevoked"
    USER_SESSIONS_REVOKED = "userSessionsRevoked"
    TOKEN_REFRESH_SUCCEEDED = "tokenRefreshSucceeded"
    TOKEN_REFRESH_DENIED = "tokenRefreshDenied"
    REFRESH_TOKEN_ROTATED = "refreshTokenRotated"
    REFRESH_TOKEN_REUSE_DETECTED = "refreshTokenReuseDetected"
    LOGOUT_SUCCEEDED = "logoutSucceeded"
    LOGOUT_FAILED = "logoutFailed"
    ACCESS_TOKEN_VALIDATION_FAILED = "accessTokenValidationFailed"
    PASSWORD_RESET_REQUESTED = "passwordResetRequested"
    PASSWORD_RESET_REQUEST_DENIED = "passwordResetRequestDenied"
    # Emissao e envio do codigo de seis digitos; o nome vem do fluxo com link (TASK-AUTH-027).
    PASSWORD_RESET_TOKEN_CREATED = "passwordResetTokenCreated"
    # Codigo validado e `resetToken` emitido (ADR-014, TASK-AUTH-027).
    PASSWORD_RESET_CODE_VERIFIED = "passwordResetCodeVerified"
    PASSWORD_RESET_SUCCEEDED = "passwordResetSucceeded"
    # Falha no uso do codigo ou do `resetToken` (`RN-AUTH-23`).
    PASSWORD_RESET_DENIED = "passwordResetDenied"
    # Senha temporaria do convite (ADR-026, TASK-AUTH-037).
    TEMPORARY_PASSWORD_ISSUED = "temporaryPasswordIssued"
    TEMPORARY_PASSWORD_REISSUED = "temporaryPasswordReissued"
    TEMPORARY_PASSWORD_REVOKED = "temporaryPasswordRevoked"
    TEMPORARY_PASSWORD_EXPIRED = "temporaryPasswordExpired"
    # Troca obrigatoria no primeiro acesso; `success` falso nas recusas e na falha (TASK-AUTH-039).
    FIRST_ACCESS_PASSWORD_CHANGED = "firstAccessPasswordChanged"
    # Alteracao na sessao comum (`RN-AUTH-22`, TASK-AUTH-032), tambem com sucesso e falha.
    PASSWORD_CHANGED = "passwordChanged"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria sem tokens, hashes ou credenciais."""

    event_id: str
    # `str` so para ler linhas antigas: tipo removido do catalogo (TASK-AUTH-015) ou
    # nome anterior ao camelCase (TASK-AUTH-023).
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

