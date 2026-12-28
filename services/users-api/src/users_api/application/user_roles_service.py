"""`getUserRoles` e `replaceUserRoles`: os perfis de um usuario (TASK-USER-032, ADR-030).

A substituicao so e concluida depois que a Auth API confirma a invalidacao do cache de
autorizacao do usuario; sem a confirmacao, nada muda. Incluir ou retirar o `admin` exige
tambem `users.adminRole.assign`. Cada perfil incluido ou retirado gera evento de auditoria.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from users_api.application.errors import UserNotFoundError
from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import RoleRepository
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.permissions import (
    ADMIN_ROLE_ASSIGN,
    ROLES_READ,
    USER_ROLES_UPDATE,
    Principal,
)


class UserRolesService:
    def __init__(
        self,
        repository: RoleRepository,
        invalidator: AuthorizationCacheInvalidator,
        audit_trail: AuditTrail,
    ) -> None:
        self._repository = repository
        self._invalidator = invalidator
        self._audit_trail = audit_trail

    def get(self, principal: Principal, user_id: str) -> tuple[RoleRef, ...]:
        """`getUserRoles`: os perfis do usuario, do vinculo entre usuario e perfil."""

        require_unrestricted(principal, ROLES_READ)

        roles = self._repository.get_user_roles(user_id)
        if roles is None:
            raise UserNotFoundError

        return roles

    def replace(
        self,
        principal: Principal,
        user_id: str,
        role_codes: Sequence[str],
        correlation_id: str | None,
    ) -> tuple[RoleRef, ...]:
        """`replaceUserRoles`: substitui a lista completa e so responde depois da
        invalidacao do cache do usuario (ADR-030)."""

        require_unrestricted(principal, USER_ROLES_UPDATE)

        def invalidate(user_ids: tuple[str, ...]) -> None:
            self._invalidator.invalidate_users(user_ids, correlation_id)

        # Sem a confirmacao, AuthorizationCacheUnavailableError sobe antes do commit: 503.
        result = self._repository.replace_user_roles(
            user_id,
            role_codes,
            principal.has_unrestricted(ADMIN_ROLE_ASSIGN),
            invalidate,
        )

        for code in result.added:
            self._record(AuditAction.USER_ROLE_ASSIGNED, user_id, code, principal, correlation_id)
        for code in result.removed:
            self._record(AuditAction.USER_ROLE_REVOKED, user_id, code, principal, correlation_id)

        return result.roles

    def _record(
        self,
        action: AuditAction,
        user_id: str,
        role_code: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="user",
                resource_id=user_id,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata={"role": role_code},
            )
        )
