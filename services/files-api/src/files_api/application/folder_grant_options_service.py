"""Opcoes da tela de conceder acesso (`getFolderGrantOptions`; SPEC-002, D1 do plano).

O servidor monta as opcoes, e o responsavel nao precisa de `users.roles.read` nem de
`structures.*.read`. Sem uma das duas fontes, 503: a tela nao oferece opcoes
incompletas.
"""

from __future__ import annotations

from dataclasses import dataclass

from files_api.application.folder_access import FolderAccess
from files_api.application.folder_service import actor_id
from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    OrganizationDirectory,
)
from files_api.application.ports.user_access_directory import (
    RoleEntry,
    UserAccessDirectory,
)
from files_api.domain.permissions import Principal


@dataclass(frozen=True, slots=True)
class FolderGrantOptions:
    roles: tuple[RoleEntry, ...]
    properties: tuple[DirectoryProperty, ...]


class FolderGrantOptionsService:
    def __init__(
        self,
        access: FolderAccess,
        users: UserAccessDirectory,
        organization: OrganizationDirectory,
    ) -> None:
        self._access = access
        self._users = users
        self._organization = organization

    def options(
        self, principal: Principal, folder_id: str, correlation_id: str | None
    ) -> FolderGrantOptions:
        actor_id(principal)
        folder = self._access.folder_or_404(folder_id)
        context = self._access.context(principal, correlation_id, for_management=True)
        self._access.require_manager(context, folder.owner)

        # O cliente de Usuarios ja tira o `admin` e ordena pelo nome.
        roles = self._users.list_roles(correlation_id)
        properties = tuple(
            sorted(
                (
                    DirectoryProperty(
                        property_id=entry.property_id,
                        name=entry.name,
                        property_type=entry.property_type,
                        sectors=tuple(
                            sorted(entry.sectors, key=lambda s: (s.name.lower(), s.sector_id))
                        ),
                    )
                    for entry in self._organization.list_property_directory(correlation_id)
                ),
                key=lambda entry: (entry.name.lower(), entry.property_id),
            )
        )
        return FolderGrantOptions(roles=roles, properties=properties)
