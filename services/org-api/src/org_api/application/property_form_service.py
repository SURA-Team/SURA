"""Casos de uso do formulario de propriedade: `getPropertyFormOptions` e
`listPropertyManagers` (TASK-ORG-020)."""

from __future__ import annotations

from org_api.application.errors import DependencyUnavailableError, PermissionDeniedError
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectory,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.domain.permissions import PROPERTIES_READ, Principal
from org_api.domain.property_form_options import (
    PropertyFormOptions,
    property_form_options,
)


class PropertyFormService:
    """Opcoes de selecao e busca de responsaveis do cadastro e da edicao de propriedade."""

    def __init__(self, manager_directory: PropertyManagerDirectory) -> None:
        self._manager_directory = manager_directory

    def form_options(self, principal: Principal) -> PropertyFormOptions:
        """Tipos, situacoes e UFs, sem consultar outro servico."""

        _require_read(principal)

        return property_form_options()

    def list_managers(
        self,
        principal: Principal,
        query: str | None,
        limit: int,
    ) -> tuple[PropertyManager, ...]:
        """Repassa `query` e `limit` ao Servico de Usuarios e devolve os itens na mesma ordem.

        Quem pode ser responsavel, a busca e a ordenacao sao do Servico de Usuarios
        (TASK-ORG-020, D2 e D4). Sem resposta dele, HTTP 503 com `SERVICE_UNAVAILABLE`.
        """

        _require_read(principal)

        try:
            return tuple(self._manager_directory.search(query, limit))
        except PropertyManagerDirectoryUnavailableError as exc:
            raise DependencyUnavailableError from exc


def _require_read(principal: Principal) -> None:
    if not principal.has_unrestricted(PROPERTIES_READ):
        raise PermissionDeniedError(PROPERTIES_READ)
