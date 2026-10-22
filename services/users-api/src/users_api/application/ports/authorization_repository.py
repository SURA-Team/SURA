"""Ports de persistencia de perfis, permissoes e vinculos."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol

from users_api.domain.authorization import CatalogChange, Grant, PermissionDefinition
from users_api.domain.user import PropertyManagerCandidate


class AuthorizationRepository(Protocol):
    def list_user_roles(self, user_id: str) -> tuple[str, ...]: ...

    def list_active_permission_codes(self) -> tuple[str, ...]: ...

    def list_role_grants(self, role_codes: Sequence[str]) -> list[Grant]:
        """Permissoes nao descontinuadas vinculadas aos perfis informados."""
        ...

    def list_roles_granting(self, permission_code: str) -> tuple[str, ...]:
        """Perfis que concedem a permissao nao descontinuada, com ou sem escopo."""
        ...

    def list_active_users_with_roles(
        self, role_codes: Sequence[str]
    ) -> list[PropertyManagerCandidate]:
        """Usuarios `active` com algum dos perfis informados, sem repeticao."""
        ...


class PermissionCatalogRepository(Protocol):
    def replace_catalog(
        self,
        service: str,
        permissions: Sequence[PermissionDefinition],
        before_commit: Callable[[CatalogChange], None],
    ) -> CatalogChange:
        """Substitui o catalogo do servico em uma transacao.

        `before_commit` roda antes da confirmacao; se levantar, nada muda.
        """
        ...
