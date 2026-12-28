"""Contexto de acesso de quem consulta, a cada pedido (SPEC-002, pesquisa R1; ADR-054, item 8).

Tres consultas em paralelo, sem cache nem replica: os perfis e o vinculo oficial, em
Usuarios, e as responsabilidades, em Estrutura Organizacional. A fonte que nao responde
fica marcada como desconhecida no contexto: o caminho que dependia dela nao vale, e a
abertura direta responde 503 quando a negacao dependeu dela (ADR-007).

Quem tem `files.folders.readAll` le todas as pastas sem consulta nenhuma. Para gerir
(criar pasta, conceder, ver as opcoes), as consultas acontecem sempre, porque a gestao
depende de ser responsavel da unidade dona, e nao da Diretoria.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import Executor, ThreadPoolExecutor

from files_api.application.ports.organization_directory import (
    ManagedUnits,
    OrganizationDirectory,
)
from files_api.application.ports.user_access_directory import (
    DirectoryUnavailableError,
    OfficialLink,
    UserAccessDirectory,
)
from files_api.domain.access import AccessContext
from files_api.domain.permissions import FILES_FOLDERS_READ_ALL, Principal

_UNKNOWN = object()


class AccessContextService:
    def __init__(
        self,
        users: UserAccessDirectory,
        organization: OrganizationDirectory,
        executor: Executor | None = None,
    ) -> None:
        self._users = users
        self._organization = organization
        self._executor = executor or ThreadPoolExecutor(
            max_workers=12, thread_name_prefix="files-access-context"
        )

    def build(
        self,
        principal: Principal,
        correlation_id: str | None,
        *,
        for_management: bool = False,
    ) -> AccessContext:
        has_read_all = principal.has_unrestricted(FILES_FOLDERS_READ_ALL)
        user_id = principal.user_id
        if user_id is None:
            # Sem usuario no token nao ha caminho a conferir: so a Diretoria le.
            return AccessContext(user_id=None, has_read_all=has_read_all)
        if has_read_all and not for_management:
            return AccessContext(user_id=user_id, has_read_all=True)

        roles = self._executor.submit(
            _guarded, lambda: self._users.get_roles(user_id, correlation_id)
        )
        link = self._executor.submit(
            _guarded, lambda: self._users.get_official_link(user_id, correlation_id)
        )
        managed = self._executor.submit(
            _guarded, lambda: self._organization.get_managed_units(user_id, correlation_id)
        )
        roles_result = roles.result()
        link_result = link.result()
        managed_result = managed.result()

        official = link_result if isinstance(link_result, OfficialLink) else None
        units = managed_result if isinstance(managed_result, ManagedUnits) else ManagedUnits()

        return AccessContext(
            user_id=user_id,
            has_read_all=has_read_all,
            roles=roles_result if isinstance(roles_result, frozenset) else frozenset(),
            official_property_id=official.property_id if official else None,
            official_sector_id=official.sector_id if official else None,
            managed_properties=units.properties,
            managed_property_sectors=units.property_sectors,
            roles_known=roles_result is not _UNKNOWN,
            link_known=link_result is not _UNKNOWN,
            managers_known=managed_result is not _UNKNOWN,
        )

    def official_link(
        self, principal: Principal, correlation_id: str | None
    ) -> OfficialLink | None:
        """Vinculo oficial para a unidade dona da pasta da raiz (FR-002)."""

        if principal.user_id is None:
            return None
        return self._users.get_official_link(principal.user_id, correlation_id)


def _guarded[T](call: Callable[[], T]) -> T | object:
    try:
        return call()
    except DirectoryUnavailableError:
        return _UNKNOWN
