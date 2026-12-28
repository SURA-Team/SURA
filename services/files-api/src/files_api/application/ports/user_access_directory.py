"""Port do Servico de Usuarios para o acesso as pastas (SPEC-002, pesquisa R1).

Perfis (`getUserAuthorization`, so `roles`), vinculo oficial (`getUserOfficialLink`),
lista de perfis (`listRoleDirectory`, D1 do plano) e nomes (`lookupUsersByIds`), tudo
com o token de servico do ADR-031, sem cache e sem replica (ADR-054, item 8).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


class DirectoryUnavailableError(Exception):
    """A dependencia nao respondeu: o que dependia dela e negado (ADR-007, *fail closed*)."""


@dataclass(frozen=True, slots=True)
class OfficialLink:
    property_id: str
    sector_id: str | None = None


@dataclass(frozen=True, slots=True)
class RoleEntry:
    code: str
    name: str


class UserAccessDirectory(Protocol):
    def get_roles(self, user_id: str, correlation_id: str | None) -> frozenset[str]:
        """Perfis da pessoa no momento da consulta; levanta `DirectoryUnavailableError`."""
        ...

    def get_official_link(self, user_id: str, correlation_id: str | None) -> OfficialLink | None:
        """Vinculo oficial vigente, ou `None` (como o administrador inicial, ADR-030)."""
        ...

    def list_roles(self, correlation_id: str | None) -> tuple[RoleEntry, ...]:
        """Perfis cadastrados, sem o `admin`, ordenados pelo nome."""
        ...

    def lookup_users(
        self,
        user_ids: Iterable[str],
        correlation_id: str | None,
    ) -> dict[str, str]:
        """Nome de cada usuario encontrado; o desconhecido nao volta."""
        ...
