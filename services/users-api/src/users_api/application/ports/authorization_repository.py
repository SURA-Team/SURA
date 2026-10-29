"""Ports de persistencia de perfis, permissoes e vinculos."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol

from users_api.domain.authorization import (
    CatalogChange,
    CatalogPermission,
    Grant,
    PermissionDefinition,
    Role,
)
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


class RoleRepository(Protocol):
    """Perfis e as permissoes vinculadas (TASK-USER-015)."""

    def list_roles(self, offset: int, limit: int) -> tuple[tuple[Role, ...], int]:
        """Pagina de perfis ordenada por `name` (e `code`, no empate) e o total."""
        ...

    def get_role(self, code: str) -> Role | None: ...

    def create_role(self, code: str, name: str, description: str | None) -> Role:
        """Cadastra um perfil sem permissoes; lanca RoleAlreadyExistsError no codigo repetido."""
        ...

    def update_role(self, code: str, name: str, description: str | None) -> Role:
        """Substitui nome e descricao; lanca RoleNotFoundError se o perfil nao existe."""
        ...

    def delete_role(self, code: str) -> None:
        """Exclui o perfil sem uso; lanca RoleNotFoundError, RoleDeletionProtectedError
        (o `admin`) e RoleInUseError com as contagens de cargos e usuarios."""
        ...

    def list_catalog(
        self, service: str | None, include_discontinued: bool
    ) -> tuple[CatalogPermission, ...]:
        """Catalogo registrado, ordenado por `code`."""
        ...

    def replace_role_permissions(
        self,
        code: str,
        grants: Sequence[Grant],
        before_commit: Callable[[tuple[str, ...]], None],
    ) -> tuple[Role, tuple[str, ...]] | None:
        """Substitui as permissoes do perfil em uma transacao.

        `before_commit` recebe os usuarios com o perfil e roda antes da confirmacao; se
        levantar, nada muda. Devolve o perfil gravado e esses usuarios, ou None se o
        perfil nao existe.
        """
        ...
