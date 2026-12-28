"""Port dos responsaveis de propriedade em Estrutura Organizacional (SPEC-013, T057).

`checkUserPropertyManagerChange` calcula o efeito sem gravar; `applyUserPropertyManagerChange`
o aplica, idempotente pela chave da operacao (pesquisa D5). Os bloqueios do org-api viram os
erros abaixo, com o mesmo codigo do contrato (pesquisa D9). O 400 com `details.field` igual a
`primaryManagers` vira `InvalidFieldError("primaryManagers")`.
"""

from __future__ import annotations

from typing import Protocol

from users_api.domain.property_managers import (
    LastManagerProperty,
    PrimaryManagerBlock,
    PropertyManagerChange,
    PropertyManagerChangeResult,
)


class PropertyManagersUnavailableError(Exception):
    """Estrutura Organizacional sem resposta, com 5xx, com o circuito aberto ou com uma
    resposta inutilizavel: a operacao nao e feita (HTTP 503)."""


class LastPropertyManagerError(Exception):
    """O usuario e o unico responsavel de uma propriedade (`USER_IS_LAST_PROPERTY_MANAGER`,
    `RN-ORG-39` e `RN-USER-85`). `properties` traz o nome de cada propriedade, repassado do
    org-api (research D11)."""

    def __init__(
        self,
        property_ids: tuple[str, ...],
        properties: tuple[LastManagerProperty, ...] = (),
    ) -> None:
        super().__init__(property_ids)
        self.property_ids = property_ids
        self.properties = properties


class PrimaryPropertyManagerError(Exception):
    """O usuario e o principal de uma propriedade com outros responsaveis, e
    `primaryManagers` nao traz o novo principal (`USER_IS_PRIMARY_PROPERTY_MANAGER`,
    `RN-ORG-38`)."""

    def __init__(self, properties: tuple[PrimaryManagerBlock, ...]) -> None:
        super().__init__(properties)
        self.properties = properties


class PropertyManagers(Protocol):
    def check(
        self, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        """`checkUserPropertyManagerChange`. Lanca LastPropertyManagerError,
        PrimaryPropertyManagerError, InvalidFieldError(`primaryManagers`) e
        PropertyManagersUnavailableError."""
        ...

    def apply(
        self, operation_id: str, change: PropertyManagerChange, correlation_id: str | None
    ) -> PropertyManagerChangeResult:
        """`applyUserPropertyManagerChange` com a chave da operacao: o identificador da
        transferencia ou o `inactivationId`. Mesmos erros de `check`."""
        ...
