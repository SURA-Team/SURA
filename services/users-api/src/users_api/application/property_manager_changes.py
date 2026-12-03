"""Responsaveis de propriedade na transferencia e na inativacao (SPEC-013, ADR-040).

Chama `check` e `apply` em Estrutura Organizacional e completa o 409
`USER_IS_PRIMARY_PROPERTY_MANAGER` com o nome de cada responsavel que fica, lido da base do
Servico de Usuarios (pesquisa D9). O nome da propriedade ja vem do org-api.
"""

from __future__ import annotations

from dataclasses import replace

from users_api.application.ports.property_managers import (
    PrimaryPropertyManagerError,
    PropertyManagers,
)
from users_api.application.ports.user_repository import UserRepository
from users_api.domain.property_managers import (
    PropertyManagerChange,
    PropertyManagerChangeResult,
    RemainingManager,
)


class PropertyManagerChanges:
    def __init__(self, port: PropertyManagers, users: UserRepository) -> None:
        self._port = port
        self._users = users

    def check(
        self, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        try:
            return self._port.check(change, correlation_id)
        except PrimaryPropertyManagerError as error:
            raise self._named(error) from error

    def apply(
        self, operation_id: str, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        try:
            return self._port.apply(operation_id, change, correlation_id)
        except PrimaryPropertyManagerError as error:
            raise self._named(error) from error

    def _named(self, error: PrimaryPropertyManagerError) -> PrimaryPropertyManagerError:
        """O mesmo bloqueio, com o nome de quem tem nome; sem nome, so o identificador."""

        ids = list(
            dict.fromkeys(
                manager.user_id
                for block in error.properties
                for manager in block.remaining_managers
            )
        )
        names = self._users.names_by_ids(ids)

        return PrimaryPropertyManagerError(
            tuple(
                replace(
                    block,
                    remaining_managers=tuple(
                        RemainingManager(manager.user_id, names.get(manager.user_id))
                        for manager in block.remaining_managers
                    ),
                )
                for block in error.properties
            )
        )
