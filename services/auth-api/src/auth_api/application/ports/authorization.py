"""Ports da resolucao de permissoes (TASK-AUTH-018, ADR-007, ADR-009).

O Servico de Usuarios e a fonte dos perfis e das permissoes (`getUserAuthorization`); a
Auth API guarda o resultado em cache no Redis ate a invalidacao pedida por ele.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

# Vocabulario fechado de `scope` do ADR-007.
PERMISSION_SCOPES = frozenset({"self", "team", "sector", "property", "managementChain"})


@dataclass(frozen=True, slots=True)
class Permission:
    """Permissao efetiva; sem `scope` e irrestrita, com `scope` e condicional (ADR-007)."""

    code: str
    scope: str | None = None


@dataclass(frozen=True, slots=True)
class UserAuthorization:
    """Codigos dos perfis e permissoes de um usuario, como o Servico de Usuarios os devolve."""

    user_id: str
    roles: tuple[str, ...]
    permissions: tuple[Permission, ...]


class AuthorizationSourceUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu de forma utilizavel; nada foi confirmado."""


class UserNotAuthorizableError(Exception):
    """O usuario nao existe ou esta em situacao sem acesso (`USER_INVALID_STATE`)."""


class AuthorizationCacheUnavailableError(Exception):
    """O cache de autorizacao nao pode ser lido nem alterado."""


class AuthorizationUnavailableError(Exception):
    """A permissao nao pode ser resolvida; a operacao e recusada (fail closed)."""


class AuthorizationSource(Protocol):
    """Consulta dos perfis e permissoes de um usuario no Servico de Usuarios."""

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization: ...


@dataclass(frozen=True, slots=True)
class CacheStamp:
    """Versoes lidas antes da consulta a fonte.

    Uma entrada gravada com versoes antigas e ignorada na leitura: assim, uma invalidacao
    que chega enquanto a fonte e consultada nunca e desfeita pela gravacao seguinte.
    """

    global_version: int
    user_version: int


@dataclass(frozen=True, slots=True)
class CachedAuthorization:
    authorization: UserAuthorization | None
    stamp: CacheStamp


class AuthorizationCache(Protocol):
    """Cache das autorizacoes por usuario, valido ate a invalidacao (ADR-009)."""

    def read(self, user_id: str) -> CachedAuthorization: ...

    def write(self, user_id: str, stamp: CacheStamp, authorization: UserAuthorization) -> None: ...

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None: ...

    def invalidate_all(self) -> None: ...
