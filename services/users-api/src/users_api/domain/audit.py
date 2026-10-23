"""Eventos de auditoria do Servico de Usuarios (ADR-008).

Nunca recebem token, senha ou outro segredo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any


class AuditCategory(StrEnum):
    REGISTRATION_CHANGES = "registration_changes"
    SECURITY = "security"


class AuditAction(StrEnum):
    PERMISSION_CATALOG_REGISTERED = "PermissionCatalogRegistered"
    USER_INACTIVATED = "UserInactivated"
    USER_SESSIONS_REVOKED = "UserSessionsRevoked"
    JOB_TITLE_ROLES_REPLACED = "JobTitleRolesReplaced"
    ROLE_PERMISSIONS_REPLACED = "RolePermissionsReplaced"
    # Convite (TASK-USER-005): o registro do convidado e o resultado de cada envio.
    USER_INVITED = "UserInvited"
    INVITATION_SENT = "InvitationSent"
    INVITATION_EXPIRED = "InvitationExpired"
    INVITATION_RESENT = "InvitationResent"
    INVITATION_CANCELLED = "InvitationCancelled"
    TEMPORARY_PASSWORD_REVOKED = "TemporaryPasswordRevoked"
    # Transferencia de propriedade ou de setor (TASK-USER-017).
    USER_TRANSFERRED = "UserTransferred"
    # Acesso negado, na categoria `security`: o 401 e o 403 sao eventos distintos
    # (`RN-AUTH-28`, `RN-AUTH-29`, TASK-AUTH-028).
    ACCESS_TOKEN_VALIDATION_FAILED = "AccessTokenValidationFailed"
    ACCESS_FORBIDDEN = "AccessForbidden"
    # Primeiro acesso (TASK-USER-021): passagem a cadastro pendente e autocadastro.
    USER_REGISTRATION_STARTED = "UserRegistrationStarted"
    USER_REGISTRATION_COMPLETED = "UserRegistrationCompleted"


@dataclass(frozen=True, slots=True)
class AuditEvent:
    event_id: str
    action: AuditAction
    resource_type: str
    resource_id: str
    user_id: str | None
    correlation_id: str | None
    success: bool = True
    category: AuditCategory = AuditCategory.REGISTRATION_CHANGES
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
