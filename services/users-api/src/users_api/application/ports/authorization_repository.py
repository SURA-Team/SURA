"""Ports de persistencia de perfis, permissoes e vinculos."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Protocol

from users_api.domain.authorization import (
    ActivePermission,
    CatalogChange,
    CatalogPermission,
    Grant,
    PermissionDefinition,
    Role,
)
from users_api.domain.job_title_roles import RoleRef
from users_api.domain.user import PropertyManagerCandidate


@dataclass(frozen=True, slots=True)
class ReplaceUserRolesResult:
    """Resultado de `replaceUserRoles`: os perfis finais e o que mudou (para a auditoria)."""

    roles: tuple[RoleRef, ...]
    added: tuple[str, ...]
    removed: tuple[str, ...]


class AuthorizationRepository(Protocol):
    def list_user_roles(self, user_id: str) -> tuple[str, ...]: ...

    def list_active_permission_codes(self) -> tuple[str, ...]: ...

    def list_active_permissions(self) -> tuple[ActivePermission, ...]:
        """Permissoes nao descontinuadas, com `includedInAdmin` (SPEC-002)."""
        ...

    def list_role_grants(self, role_codes: Sequence[str]) -> list[Grant]:
        """Permissoes nao descontinuadas vinculadas aos perfis informados."""
        ...

    def list_roles_granting(
        self, permission_code: str, with_scope: bool | None = None
    ) -> tuple[str, ...]:
        """Perfis que concedem a permissao nao descontinuada.

        `with_scope` nulo: com ou sem escopo; `False`: so a concessao sem escopo; `True`:
        so a concessao com escopo `property` (SPEC-020).
        """
        ...

    def list_active_users_with_roles(
        self, role_codes: Sequence[str], property_id: str | None = None
    ) -> list[PropertyManagerCandidate]:
        """Usuarios `active` com algum dos perfis informados, sem repeticao.

        Com `property_id`, so os que tem vinculo oficial nessa propriedade (SPEC-020).
        """
        ...


class PermissionCatalogRepository(Protocol):
    def replace_catalog(
        self,
        service: str,
        permissions: Sequence[PermissionDefinition],
        before_commit: Callable[[CatalogChange], None],
    ) -> CatalogChange:
        """Substitui o catalogo do servico em uma transacao.

        `before_commit` roda antes da confirmacao; se levantar, nada muda. Quando o
        `includedInAdmin` de uma permissao ja registrada muda, o resultado traz os codigos
        em `admin_access_changed` e os usuarios com o `admin` em `admin_user_ids`.
        """
        ...


class RoleRepository(Protocol):
    """Perfis e as permissoes vinculadas (TASK-USER-015)."""

    def list_roles(self, offset: int, limit: int) -> tuple[tuple[Role, ...], int]:
        """Pagina de perfis ordenada por `name` (e `code`, no empate) e o total."""
        ...

    def list_role_directory(self) -> tuple[RoleRef, ...]:
        """Todos os perfis, menos o `admin`, so com codigo e nome, ordenados por `name` (e
        `code`, no empate), para `listRoleDirectory` (SPEC-002)."""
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

    def get_user_roles(self, user_id: str) -> tuple[RoleRef, ...] | None:
        """Perfis do usuario, com nome, ordenados; None se o usuario nao existe."""
        ...

    def replace_user_roles(
        self,
        user_id: str,
        role_codes: Sequence[str],
        admin_assign_allowed: bool,
        before_commit: Callable[[tuple[str, ...]], None],
    ) -> ReplaceUserRolesResult:
        """Substitui os perfis do usuario em uma transacao (ADR-030).

        Lanca, sem alterar nada: UserNotFoundError; UserWithoutRolesError (lista vazia);
        InvalidFieldError(`roles`) (perfil inexistente); PermissionDeniedError
        (`users.adminRole.assign`) quando inclui ou retira o `admin` sem a permissao;
        UserInvalidStateError (inativo ou convite cancelado); AdminMinimumError. Chama
        `before_commit` com o usuario antes da confirmacao; se levantar, nada muda.
        """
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
