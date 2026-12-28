"""Eventos de auditoria estruturados do auth-api."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from auth_api.domain.request_origin import current_client_ip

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
        # Nenhum evento leva o e-mail (SPEC-003, data-model.md; `RNF-LGPD-01`).
        "email",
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
        # Segredo do servico no pedido do token de servico (SPEC-004, ADR-031).
        "servicesecret",
        "service_secret",
        "client_secret",
        "token",
        "tokenhash",
        "token_hash",
    }
)


class AuditCategory(str, Enum):
    """Categorias de auditoria do ADR-008, com os mesmos valores do org-api e do users-api."""

    REGISTRATION_CHANGES = "registration_changes"
    SECURITY = "security"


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
    # Senha temporaria do convite (ADR-026, TASK-AUTH-037) e da reativacao (ADR-056); a
    # finalidade vai em `purpose`, nos metadados.
    TEMPORARY_PASSWORD_ISSUED = "temporaryPasswordIssued"
    TEMPORARY_PASSWORD_REISSUED = "temporaryPasswordReissued"
    TEMPORARY_PASSWORD_REVOKED = "temporaryPasswordRevoked"
    TEMPORARY_PASSWORD_EXPIRED = "temporaryPasswordExpired"
    # Troca obrigatoria no primeiro acesso; `success` falso nas recusas e na falha (TASK-AUTH-039).
    FIRST_ACCESS_PASSWORD_CHANGED = "firstAccessPasswordChanged"
    # Alteracao na sessao comum (`RN-AUTH-22`, TASK-AUTH-032), tambem com sucesso e falha.
    PASSWORD_CHANGED = "passwordChanged"
    # Sessao restrita numa rota que ela nao pode usar: o 403 `AUTH_PASSWORD_CHANGE_REQUIRED`,
    # distinto do 401 `accessTokenValidationFailed` (`RN-AUTH-29`, TASK-AUTH-021).
    ACCESS_FORBIDDEN = "accessForbidden"
    # Bloqueio do login por tentativas invalidas e o fim dele (SPEC-003, ADR-041;
    # RF-AUTH-11, RF-AUTH-12, RN-AUTH-17 e RN-AUTH-18).
    LOGIN_BLOCKED = "loginBlocked"
    LOGIN_UNBLOCKED = "loginUnblocked"

    # Pedido do token de servico recusado: servico nao cadastrado ou segredo errado. O motivo
    # fica so em `reason`; a resposta publica e a mesma (ADR-031, SPEC-004, FR-016).
    SERVICE_TOKEN_DENIED = "serviceTokenDenied"


# Motivos do bloqueio do login (SPEC-003, data-model.md, "Eventos de auditoria novos", e R4).
# `loginFailed` com `blocked`: a tentativa recusada com 429 pelo bloqueio ou pela reserva.
LOGIN_FAILED_REASON_BLOCKED = "blocked"
LOGIN_BLOCKED_REASON_INVALID_ATTEMPTS = "invalidAttempts"
LOGIN_UNBLOCKED_REASON_PASSWORD_RESET = "passwordReset"
LOGIN_UNBLOCKED_REASON_EXPIRED = "expired"
# Metadado com o fim do bloqueio, em ISO 8601, nos dois eventos.
LOGIN_LOCKOUT_BLOCKED_UNTIL_METADATA_KEY = "blockedUntil"


class AuditResourceType(str, Enum):
    """Recurso sobre o qual a acao auditada age (secao 7 do HLD geral, ADR-008, TASK-AUTH-021).

    O identificador do recurso nunca e dado de contato nem credencial: so identificadores
    internos (sessao, refresh token, dispositivo, usuario, solicitacao) ou o caminho da rota.
    """

    SESSION = "session"
    REFRESH_TOKEN = "refreshToken"
    DEVICE = "device"
    USER = "user"
    PASSWORD_RESET_REQUEST = "passwordResetRequest"
    # O mesmo nome do org-api para o acesso negado a uma rota (TASK-AUTH-028).
    ROUTE = "route"
    # Servico do SURA que pediu o token de servico; o identificador e o `serviceId` (SPEC-004).
    SERVICE = "service"


# Um tipo de recurso fixo por tipo de evento: todo evento do catalogo tem recurso.
AUDIT_EVENT_RESOURCE_TYPES: dict[AuditEventType, AuditResourceType] = {
    AuditEventType.LOGIN_SUCCEEDED: AuditResourceType.SESSION,
    AuditEventType.LOGIN_FAILED: AuditResourceType.SESSION,
    AuditEventType.SESSION_CREATED: AuditResourceType.SESSION,
    AuditEventType.SESSION_EXPIRED: AuditResourceType.SESSION,
    AuditEventType.SESSION_LOGGED_OUT: AuditResourceType.SESSION,
    AuditEventType.SESSION_REVOKED: AuditResourceType.SESSION,
    AuditEventType.SESSION_COMPROMISED: AuditResourceType.SESSION,
    AuditEventType.LOGOUT_SUCCEEDED: AuditResourceType.SESSION,
    AuditEventType.LOGOUT_FAILED: AuditResourceType.SESSION,
    AuditEventType.DEVICE_REVOKED: AuditResourceType.DEVICE,
    AuditEventType.USER_SESSIONS_REVOKED: AuditResourceType.USER,
    AuditEventType.TOKEN_REFRESH_SUCCEEDED: AuditResourceType.REFRESH_TOKEN,
    AuditEventType.TOKEN_REFRESH_DENIED: AuditResourceType.REFRESH_TOKEN,
    AuditEventType.REFRESH_TOKEN_ROTATED: AuditResourceType.REFRESH_TOKEN,
    AuditEventType.REFRESH_TOKEN_REUSE_DETECTED: AuditResourceType.REFRESH_TOKEN,
    AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED: AuditResourceType.ROUTE,
    AuditEventType.PASSWORD_RESET_REQUESTED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.PASSWORD_RESET_REQUEST_DENIED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.PASSWORD_RESET_TOKEN_CREATED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.PASSWORD_RESET_CODE_VERIFIED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.PASSWORD_RESET_SUCCEEDED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.PASSWORD_RESET_DENIED: AuditResourceType.PASSWORD_RESET_REQUEST,
    AuditEventType.TEMPORARY_PASSWORD_ISSUED: AuditResourceType.USER,
    AuditEventType.TEMPORARY_PASSWORD_REISSUED: AuditResourceType.USER,
    AuditEventType.TEMPORARY_PASSWORD_REVOKED: AuditResourceType.USER,
    AuditEventType.TEMPORARY_PASSWORD_EXPIRED: AuditResourceType.USER,
    AuditEventType.FIRST_ACCESS_PASSWORD_CHANGED: AuditResourceType.USER,
    AuditEventType.PASSWORD_CHANGED: AuditResourceType.USER,
    AuditEventType.ACCESS_FORBIDDEN: AuditResourceType.ROUTE,
    # O bloqueio e da identidade; sem identidade existente, o recurso fica vazio.
    AuditEventType.LOGIN_BLOCKED: AuditResourceType.USER,
    AuditEventType.LOGIN_UNBLOCKED: AuditResourceType.USER,
    AuditEventType.SERVICE_TOKEN_DENIED: AuditResourceType.SERVICE,
}

# Todo evento do auth-api e de seguranca (ADR-008, TASK-AUTH-021): login, sessao, renovacao,
# acesso negado e tambem a troca, a redefinicao e a senha temporaria, por decisao do
# executor da TASK-AUTH-021 de 2026-11-15. O auth-api nao altera cadastro (ADR-025): os
# eventos de alteracao de cadastro sao do users-api e do org-api.
AUDIT_EVENT_CATEGORIES: dict[AuditEventType, AuditCategory] = {
    event_type: AuditCategory.SECURITY for event_type in AuditEventType
}


def audit_resource_type(event_type: AuditEventType) -> AuditResourceType:
    """Tipo de recurso do evento; um tipo fora do mapa levanta KeyError, nunca fica sem recurso."""

    return AUDIT_EVENT_RESOURCE_TYPES[event_type]


def audit_category(event_type: AuditEventType) -> AuditCategory:
    """Categoria do evento; um tipo fora do mapa levanta KeyError, nunca fica sem categoria."""

    return AUDIT_EVENT_CATEGORIES[event_type]


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """Evento de auditoria sem tokens, hashes ou credenciais.

    Registra usuario, endereco IP, acao (`event_type`), recurso, resultado (`success`),
    data e hora e identificador de correlacao (secao 7 do HLD geral, ADR-008, TASK-AUTH-021). O
    identificador do recurso fica vazio quando a acao nao chegou a ter um, como no login
    recusado ou no token ausente.
    """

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
    resource_type: AuditResourceType | None = None
    resource_id: str | None = None
    correlation_id: str | None = None
    # Dado pessoal (ADR-008). Sem valor informado, e o IP da requisicao em andamento.
    ip_address: str | None = field(default_factory=current_client_ip)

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
            f"resource_type={self.resource_type!r}, "
            f"resource_id={self.resource_id!r}, "
            f"correlation_id={self.correlation_id!r}, "
            "ip_address=<redacted>, "
            "metadata=<redacted>"
            ")"
        )

    __str__ = __repr__

