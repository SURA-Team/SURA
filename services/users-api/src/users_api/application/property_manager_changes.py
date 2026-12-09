"""Responsaveis de propriedade na transferencia e na inativacao (SPEC-013, ADR-040).

Chama `check` e `apply` em Estrutura Organizacional e completa o 409
`USER_IS_PRIMARY_PROPERTY_MANAGER` com o nome de cada responsavel que fica, lido da base do
Servico de Usuarios (pesquisa D9). O nome da propriedade ja vem do org-api.

O cargo e a propriedade do vinculo de quem fica (research D10) vem da propria base, e os
nomes, de `lookupPropertiesByIds` e `lookupJobTitlesByIds` do org-api, numa chamada de cada,
so nesse caminho. Se elas falharem, os dois campos ficam de fora e o 409 segue, sem 503.
"""

from __future__ import annotations

from dataclasses import replace

from users_api.application.ports.property_managers import (
    PrimaryPropertyManagerError,
    PropertyManagers,
)
from users_api.application.ports.structure_names import (
    StructureNames,
    StructureNamesUnavailableError,
)
from users_api.application.ports.user_repository import UserRepository
from users_api.domain.property_managers import (
    PropertyManagerChange,
    PropertyManagerChangeResult,
    RemainingManager,
)


class PropertyManagerChanges:
    def __init__(
        self,
        port: PropertyManagers,
        users: UserRepository,
        structure_names: StructureNames | None = None,
    ) -> None:
        self._port = port
        self._users = users
        self._structure_names = structure_names

    def check(
        self, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        try:
            return self._port.check(change, correlation_id)
        except PrimaryPropertyManagerError as error:
            raise self._named(error, correlation_id) from error

    def apply(
        self, operation_id: str, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        try:
            return self._port.apply(operation_id, change, correlation_id)
        except PrimaryPropertyManagerError as error:
            raise self._named(error, correlation_id) from error

    def _named(
        self, error: PrimaryPropertyManagerError, correlation_id: str | None
    ) -> PrimaryPropertyManagerError:
        """O mesmo bloqueio, com o nome de quem tem nome; sem nome, so o identificador.
        Cargo e propriedade do vinculo quando ha vinculo e os nomes foram obtidos."""

        ids = list(
            dict.fromkeys(
                manager.user_id
                for block in error.properties
                for manager in block.remaining_managers
            )
        )
        names = self._users.names_by_ids(ids)
        links = self._link_names(ids, correlation_id)

        return PrimaryPropertyManagerError(
            tuple(
                replace(
                    block,
                    remaining_managers=tuple(
                        RemainingManager(
                            manager.user_id,
                            names.get(manager.user_id),
                            *links.get(manager.user_id, (None, None)),
                        )
                        for manager in block.remaining_managers
                    ),
                )
                for block in error.properties
            )
        )

    def _link_names(
        self, user_ids: list[str], correlation_id: str | None
    ) -> dict[str, tuple[str | None, str | None]]:
        """(cargo, propriedade) do vinculo de cada pessoa, com os nomes do org-api."""

        if self._structure_names is None or not user_ids:
            return {}

        links = self._users.official_links_by_ids(user_ids)
        if not links:
            return {}

        property_ids = sorted({property_id for property_id, _ in links.values()})
        job_title_ids = sorted({job_title_id for _, job_title_id in links.values()})
        try:
            property_names = self._structure_names.property_names(property_ids, correlation_id)
        except StructureNamesUnavailableError:
            property_names = {}
        try:
            job_title_names = self._structure_names.job_title_names(
                job_title_ids, correlation_id
            )
        except StructureNamesUnavailableError:
            job_title_names = {}

        return {
            user_id: (job_title_names.get(job_title_id), property_names.get(property_id))
            for user_id, (property_id, job_title_id) in links.items()
        }
