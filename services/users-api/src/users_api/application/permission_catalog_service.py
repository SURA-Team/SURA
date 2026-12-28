"""`registerPermissionCatalog`: registro do catalogo de permissoes de um servico (ADR-030)."""

from __future__ import annotations

import logging
import uuid
from collections.abc import Sequence

from users_api.application.errors import (
    AuthorizationCacheUnavailableError,
    InvalidCatalogError,
)
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.authorization_cache_invalidator import (
    AuthorizationCacheInvalidator,
)
from users_api.application.ports.authorization_repository import (
    PermissionCatalogRepository,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.authorization import CatalogChange, PermissionDefinition

logger = logging.getLogger(__name__)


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
        invalidacao de todo o cache; sem a confirmacao, nada muda. Quando so muda o
        `includedInAdmin` de uma permissao ja registrada, a invalidacao confirmada e a do
        cache dos usuarios com o `admin` (SPEC-002); a de todo o cache ja os abrange.
        Depois do commit, a invalidacao e repetida como melhor esforco.
        """

        codes = [permission.code for permission in permissions]
        if len(set(codes)) != len(codes):
            raise InvalidCatalogError("code")
        if any(code.split(".", 1)[0] != service for code in codes):
            raise InvalidCatalogError("code")

        def invalidate(change: CatalogChange) -> None:
            if change.discontinued:
                self._invalidator.invalidate_all(correlation_id)
            elif change.admin_access_changed:
                self._invalidator.invalidate_users(change.admin_user_ids, correlation_id)

        change = self._repository.replace_catalog(service, permissions, invalidate)

        if change.discontinued or (change.admin_access_changed and change.admin_user_ids):
            # Entre a primeira invalidacao e o commit, a Auth API pode ter recarregado o
            # cache com o estado anterior. A segunda, depois do commit, fecha essa janela;
            # e de melhor esforco, porque a mudanca ja foi gravada.
            try:
                invalidate(change)
            except AuthorizationCacheUnavailableError:
                logger.warning(
                    "Segunda invalidacao do cache de autorizacao falhou",
                    extra={"correlationId": correlation_id, "service": service},
                )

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
