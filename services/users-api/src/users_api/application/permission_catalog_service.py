"""`registerPermissionCatalog`: registro do catalogo de permissoes de um servico (ADR-030)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from users_api.application.errors import InvalidCatalogError
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import (
    PermissionCatalogRepository,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.authorization import CatalogChange, PermissionDefinition


class PermissionCatalogService:
    def __init__(
        self,
        repository: PermissionCatalogRepository,
        invalidator: AuthorizationCacheInvalidator,
        audit_trail: AuditTrail,
    ) -> None:
        self._repository = repository
        self._invalidator = invalidator
        self._audit_trail = audit_trail

    def register(
        self,
        service: str,
        permissions: Sequence[PermissionDefinition],
        correlation_id: str | None,
    ) -> CatalogChange:
        """Substitui o catalogo do servico.

        Com permissao descontinuada, so conclui depois que a Auth API confirma a
        invalidacao de todo o cache; sem a confirmacao, nada muda.
        """

        codes = [permission.code for permission in permissions]
        if len(set(codes)) != len(codes):
            raise InvalidCatalogError("code")
        if any(code.split(".", 1)[0] != service for code in codes):
            raise InvalidCatalogError("code")

        def invalidate_if_discontinued(change: CatalogChange) -> None:
            if change.discontinued:
                self._invalidator.invalidate_all(correlation_id)

        change = self._repository.replace_catalog(service, permissions, invalidate_if_discontinued)

        self._audit_trail.record(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                action=AuditAction.PERMISSION_CATALOG_REGISTERED,
                resource_type="permissionCatalog",
                resource_id=service,
                user_id=None,
                correlation_id=correlation_id,
                metadata={
                    "included": list(change.included),
                    "discontinued": list(change.discontinued),
                },
            )
        )

        return change
