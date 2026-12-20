"""`listRoles`, `getRole`, `listPermissions` e `replaceRolePermissions` (TASK-USER-015) e
`listRoleDirectory` (SPEC-002).

Perfis e catalogo vem das tabelas da TASK-USER-004. A substituicao das permissoes de um
perfil so e concluida depois que a Auth API confirma a invalidacao do cache de
autorizacao dos usuarios com o perfil (ADR-030); sem a confirmacao, nada muda.
"""

from __future__ import annotations

import logging
import math
import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidFieldError,
    RoleNotFoundError,
    RolePermissionsProtectedError,
)
from users_api.application.permission_checks import require_unrestricted
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import RoleRepository
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.authorization import CatalogPermission, Grant, Role
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.permissions import (
    ADMIN_ROLE_ASSIGN,
    ROLES_CREATE,
    ROLES_DELETE,
    ROLES_READ,
    ROLES_UPDATE,
    Principal,
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RoleListResult:
    items: tuple[Role, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int


class RoleService:
    def __init__(
        self,
        repository: RoleRepository,
        invalidator: AuthorizationCacheInvalidator,
        audit_trail: AuditTrail,
    ) -> None:
        self._repository = repository
        self._invalidator = invalidator
        self._audit_trail = audit_trail

    def list_roles(
        self, principal: Principal, page: int, page_size: int
    ) -> RoleListResult:
        """Pagina de perfis por `name`. Pagina alem da ultima devolve a ultima, como o
        parametro `page` do contrato."""

        require_unrestricted(principal, ROLES_READ)

        items, total = self._repository.list_roles((page - 1) * page_size, page_size)
        total_pages = math.ceil(total / page_size)
        effective_page = page
        if total_pages and page > total_pages:
            effective_page = total_pages
            items, total = self._repository.list_roles(
                (total_pages - 1) * page_size, page_size
            )

        return RoleListResult(items, effective_page, page_size, total, total_pages)

    def list_role_directory(self) -> tuple[RoleRef, ...]:
        """Perfis sem o `admin`, ordenados pelo nome (`listRoleDirectory`, SPEC-002).

        Sem permissao de usuario: o chamador e o Servico de Arquivos, autenticado pelo
        token de servico na rota (ADR-031). O `admin` fica de fora porque nao recebe
        concessao de pasta (ADR-054, item 5).
        """

        return self._repository.list_role_directory()

    def get_role(self, principal: Principal, code: str) -> Role:
        require_unrestricted(principal, ROLES_READ)

        role = self._repository.get_role(code)
        if role is None:
            raise RoleNotFoundError

        return role

    def create_role(
        self,
        principal: Principal,
        code: str,
        name: str,
        description: str | None,
        correlation_id: str | None,
    ) -> Role:
        """Cadastra um perfil sem permissoes. Codigo repetido lanca RoleAlreadyExistsError."""

        require_unrestricted(principal, ROLES_CREATE)

        role = self._repository.create_role(code, name, description)
        self._record(AuditAction.ROLE_CREATED, code, principal, correlation_id)

        return role

    def update_role(
        self,
        principal: Principal,
        code: str,
        name: str,
        description: str | None,
        correlation_id: str | None,
    ) -> Role:
        """Substitui nome e descricao do perfil, sem mudar o codigo."""

        require_unrestricted(principal, ROLES_UPDATE)

        role = self._repository.update_role(code, name, description)
        self._record(AuditAction.ROLE_UPDATED, code, principal, correlation_id)

        return role

    def delete_role(
        self, principal: Principal, code: str, correlation_id: str | None
    ) -> None:
        """Exclui um perfil sem uso. Lanca RoleNotFoundError, RoleDeletionProtectedError e
        RoleInUseError sem alterar nada."""

        require_unrestricted(principal, ROLES_DELETE)

        self._repository.delete_role(code)
        self._record(AuditAction.ROLE_DELETED, code, principal, correlation_id)

    def _record(
        self,
        action: AuditAction,
        code: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=action,
                resource_type="role",
                resource_id=code,
                user_id=principal.user_id,
                correlation_id=correlation_id,
            )
        )

    def list_permissions(
        self, principal: Principal, service: str | None, include_discontinued: bool
    ) -> tuple[CatalogPermission, ...]:
        require_unrestricted(principal, ROLES_READ)

        return self._repository.list_catalog(service, include_discontinued)

    def replace_permissions(
        self,
        principal: Principal,
        code: str,
        grants: Sequence[Grant],
        correlation_id: str | None,
    ) -> Role:
        """Substitui a lista completa. Ordem: perfil inexistente (404), `admin` (409), corpo
        contra o catalogo (400) e so entao a gravacao com a invalidacao (503)."""

        require_unrestricted(principal, ROLES_UPDATE)

        role = self._repository.get_role(code)
        if role is None:
            raise RoleNotFoundError
        if role.protected:
            raise RolePermissionsProtectedError

        self._validate(grants)

        def invalidate(user_ids: tuple[str, ...]) -> None:
            self._invalidator.invalidate_users(user_ids, correlation_id)

        # Sem a confirmacao, AuthorizationCacheUnavailableError sobe antes do commit: 503.
        result = self._repository.replace_role_permissions(code, grants, invalidate)
        if result is None:
            # O perfil deixou de existir entre a consulta e a gravacao.
            raise RoleNotFoundError
        updated, user_ids = result

        if user_ids:
            # Entre a primeira invalidacao e o commit, a Auth API pode ter recarregado o
            # cache com as permissoes anteriores. A segunda, depois do commit, fecha essa
            # janela; e de melhor esforco, porque a mudanca ja foi gravada.
            try:
                self._invalidator.invalidate_users(user_ids, correlation_id)
            except AuthorizationCacheUnavailableError:
                logger.warning(
                    "Segunda invalidacao do cache de autorizacao falhou",
                    extra={"correlationId": correlation_id, "role": code},
                )

        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.ROLE_PERMISSIONS_REPLACED,
                resource_type="role",
                resource_id=code,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata={
                    "permissions": [
                        _grant_metadata(grant) for grant in updated.permissions
                    ],
                    "invalidatedUsersCount": len(user_ids),
                },
            )
        )

        return updated

    def _validate(self, grants: Sequence[Grant]) -> None:
        """Cada codigo no catalogo, ativo, uma vez so, com escopo aceito, e nunca
        `users.adminRole.assign`. A recusa leva o codigo em `details.field` (contrato)."""

        catalog = {
            permission.code: permission
            for permission in self._repository.list_catalog(
                None, include_discontinued=True
            )
        }
        seen: set[str] = set()
        for grant in grants:
            permission = catalog.get(grant.code)
            if (
                permission is None
                or permission.discontinued
                or grant.code == ADMIN_ROLE_ASSIGN
                or grant.code in seen
                or (
                    grant.scope is not None
                    and grant.scope not in permission.allowed_scopes
                )
            ):
                raise InvalidFieldError(grant.code)
            seen.add(grant.code)


def _grant_metadata(grant: Grant) -> dict[str, str]:
    if grant.scope is None:
        return {"code": grant.code}

    return {"code": grant.code, "scope": grant.scope.value}
