"""Casos de uso do formulario de propriedade: `getPropertyFormOptions` e
`listPropertyManagers` (TASK-ORG-020)."""

from __future__ import annotations

from dataclasses import replace

from org_api.application.errors import DependencyUnavailableError, PermissionDeniedError
from org_api.application.official_link_names import OfficialLinkNameResolver
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.property_manager_directory import (
    PropertyManager,
    PropertyManagerDirectory,
    PropertyManagerDirectoryUnavailableError,
)
from org_api.application.scope_checks import resolve_property_reach
from org_api.domain.permissions import PROPERTIES_READ, Principal
from org_api.domain.property_form_options import (
    PropertyFormOptions,
    property_form_options,
)


class PropertyFormService:
    """Opcoes de selecao e busca de responsaveis do cadastro e da edicao de propriedade."""

    def __init__(
        self,
        manager_directory: PropertyManagerDirectory,
        official_links: OfficialLinkReader | None = None,
        link_names: OfficialLinkNameResolver | None = None,
    ) -> None:
        self._manager_directory = manager_directory
        self._official_links = official_links
        self._link_names = link_names

    def form_options(self, principal: Principal) -> PropertyFormOptions:
        """Tipos, situacoes e UFs.

        As opcoes nao apontam para nenhuma propriedade: com `structures.properties.read`
        so com escopo, bastam a permissao e o vinculo oficial; sem vinculo, 403 (DEC-016,
        q5). So entao o Servico de Usuarios e consultado, para o vinculo.
        """

        resolve_property_reach(principal, PROPERTIES_READ, self._official_links)

        return property_form_options()

    def list_managers(
        self,
        principal: Principal,
        query: str | None,
        limit: int,
        property_id: str | None = None,
    ) -> tuple[PropertyManager, ...]:
        """Repassa `query`, `limit` e `propertyId` ao Servico de Usuarios e devolve os itens
        na mesma ordem.

        Quem pode ser responsavel, a busca e a ordenacao sao do Servico de Usuarios
        (TASK-ORG-020, D2 e D4). Sem resposta dele, HTTP 503 com `SERVICE_UNAVAILABLE`.

        Com `structures.properties.read` so com escopo: sem vinculo, 403; com
        `property_id`, so a propriedade do vinculo; sem ele, como no cadastro de uma
        propriedade nova, a consulta segue sem propriedade e traz so os candidatos com a
        permissao sem escopo (SPEC-020, D7; DEC-016, q4 e q5).
        """

        reach = resolve_property_reach(principal, PROPERTIES_READ, self._official_links)
        if property_id is not None and not reach.covers(property_id):
            raise PermissionDeniedError(PROPERTIES_READ)

        try:
            managers = tuple(self._manager_directory.search(query, limit, property_id))
        except PropertyManagerDirectoryUnavailableError as exc:
            raise DependencyUnavailableError from exc

        return self._with_link_names(managers)

    def _with_link_names(
        self, managers: tuple[PropertyManager, ...]
    ) -> tuple[PropertyManager, ...]:
        """Cargo e propriedade do vinculo de cada candidato, pelos nomes do proprio banco
        (SPEC-013, research D10). Sem vinculo, os dois ficam de fora."""

        if self._link_names is None:
            return managers

        names = self._link_names.resolve(
            {manager.id: (manager.property_id, manager.job_title_id) for manager in managers}
        )

        return tuple(
            replace(
                manager,
                job_title_name=names[manager.id].job_title_name,
                link_property_name=names[manager.id].link_property_name,
            )
            if manager.id in names
            else manager
            for manager in managers
        )
