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
    # Reativacao (SPEC-016, ADR-056): o pedido pendente e o resultado.
    USER_REACTIVATION_REQUESTED = "UserReactivationRequested"
    USER_REACTIVATED = "UserReactivated"
    JOB_TITLE_ROLES_REPLACED = "JobTitleRolesReplaced"
    ROLE_PERMISSIONS_REPLACED = "RolePermissionsReplaced"
    # Cadastro, edicao e exclusao de perfis (TASK-USER-032).
    ROLE_CREATED = "RoleCreated"
    ROLE_UPDATED = "RoleUpdated"
    ROLE_DELETED = "RoleDeleted"
    # Perfis de um usuario, um evento por perfil incluido ou retirado (TASK-USER-032).
    USER_ROLE_ASSIGNED = "UserRoleAssigned"
    USER_ROLE_REVOKED = "UserRoleRevoked"
    # Edicao do proprio perfil (TASK-USER-032).
    USER_PROFILE_UPDATED = "UserProfileUpdated"
    # Convite (TASK-USER-005): o registro do convidado e o resultado de cada envio.
    USER_INVITED = "UserInvited"
    INVITATION_SENT = "InvitationSent"
    INVITATION_EXPIRED = "InvitationExpired"
    INVITATION_RESENT = "InvitationResent"
    # No cancelamento em lote (SPEC-010, D13), os dois eventos levam `reason`, `origin` e
    # `operationKey` em `metadata`, e o autor e quem fez a operacao em Estrutura Organizacional.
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
    # Limite de recusas por CPF em uso (ADR-057, item 4), sem o CPF.
    USER_REGISTRATION_CPF_REFUSED = "UserRegistrationCpfRefused"
    USER_REGISTRATION_ATTEMPTS_EXCEEDED = "UserRegistrationAttemptsExceeded"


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
