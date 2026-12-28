"""Perfis e permissoes do braco de Perfis e Permissoes (ADR-007, ADR-013, ADR-030)."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum

from users_api.domain.user import UserStatus

ADMIN_ROLE_CODE = "admin"
ADMIN_ROLE_NAME = "Administrador"

# Situacoes que nao iniciam sessao (`RN-AUTH-01`): a consulta responde `USER_INVALID_STATE`.
NON_SESSION_STATUSES = frozenset(
    {
        UserStatus.INVITATION_EXPIRED,
        UserStatus.INVITATION_CANCELLED,
        UserStatus.INACTIVE,
        UserStatus.BLOCKED,
    }
)


class PermissionScope(StrEnum):
    """Os cinco escopos do ADR-007. Enumeracao fechada."""

    SELF = "self"
    TEAM = "team"
    SECTOR = "sector"
    PROPERTY = "property"
    MANAGEMENT_CHAIN = "managementChain"


@dataclass(frozen=True, slots=True)
class PermissionDefinition:
    """Permissao declarada por um servico no catalogo."""

    code: str
    description: str
    allowed_scopes: tuple[PermissionScope, ...]
    # Falso deixa a permissao fora do acesso implicito do `admin` (`includedInAdmin`,
    # ADR-030, revisao de 2026-12-09, e ADR-054, item 5).
    included_in_admin: bool = True


@dataclass(frozen=True, slots=True)
class ActivePermission:
    """Permissao registrada e nao descontinuada, com a marcacao do acesso do `admin`."""

    code: str
    included_in_admin: bool = True


@dataclass(frozen=True, slots=True)
class Grant:
    """Permissao concedida. Sem `scope`, e irrestrita."""

    code: str
    scope: PermissionScope | None = None


@dataclass(frozen=True, slots=True)
class UserAuthorization:
    user_id: str
    roles: tuple[str, ...]
    permissions: tuple[Grant, ...]


@dataclass(frozen=True, slots=True)
class CatalogPermission:
    """Permissao registrada no catalogo, ativa ou descontinuada (`CatalogPermission`)."""

    code: str
    service: str
    description: str
    allowed_scopes: tuple[PermissionScope, ...]
    discontinued: bool
    # `includedInAdmin` do contrato; falso so na permissao fora do acesso do `admin`.
    included_in_admin: bool = True


@dataclass(frozen=True, slots=True)
class Role:
    """Perfil com as permissoes vinculadas (`Role` do contrato, TASK-USER-015).

    O `admin` (`protected`) tem todas as permissoes registradas, sem escopo, e por isso
    sai com `permissions` vazio (ADR-030).
    """

    code: str
    name: str
    protected: bool
    permissions: tuple[Grant, ...]
    # Descricao opcional do perfil, informada no cadastro e na edicao (TASK-USER-032).
    description: str | None = None


@dataclass(frozen=True, slots=True)
class CatalogChange:
    """Resultado do registro do catalogo de um servico."""

    service: str
    registered: int
    included: tuple[str, ...]
    discontinued: tuple[str, ...]
    # Permissoes ja registradas cujo `includedInAdmin` mudou neste registro (SPEC-002).
    admin_access_changed: tuple[str, ...] = ()
    # Usuarios com o `admin`, lidos so quando `admin_access_changed` nao e vazio: o cache
    # de autorizacao deles precisa ser invalidado.
    admin_user_ids: tuple[str, ...] = ()


def resolve_permissions(
    roles: Iterable[str],
    active_permissions: Iterable[ActivePermission],
    role_grants: Iterable[Grant],
) -> tuple[Grant, ...]:
    """Permissoes do usuario em `getUserAuthorization` (ADR-030 e ADR-054, item 5).

    Com o `admin`, entram sem escopo todas as permissoes ativas, menos as marcadas com
    `includedInAdmin: false`; essas so chegam pelas concessoes dos outros perfis do
    usuario, como qualquer outra. `role_grants` sao as concessoes dos perfis, ja sem as
    permissoes descontinuadas.
    """

    grants = list(role_grants)
    if ADMIN_ROLE_CODE in set(roles):
        grants.extend(
            Grant(permission.code)
            for permission in active_permissions
            if permission.included_in_admin
        )

    return merge_grants(grants)


def merge_grants(grants: Iterable[Grant]) -> tuple[Grant, ...]:
    """Uniao das permissoes dos perfis, conforme `getUserAuthorization`.

    Um codigo concedido sem escopo por algum perfil aparece uma vez, sem escopo; senao,
    aparece uma vez por escopo distinto.
    """

    scopes_by_code: dict[str, set[PermissionScope | None]] = {}
    for grant in grants:
        scopes_by_code.setdefault(grant.code, set()).add(grant.scope)

    merged: list[Grant] = []
    for code in sorted(scopes_by_code):
        scopes = scopes_by_code[code]
        if None in scopes:
            merged.append(Grant(code))
        else:
            merged.extend(Grant(code, scope) for scope in sorted(scopes))

    return tuple(merged)
