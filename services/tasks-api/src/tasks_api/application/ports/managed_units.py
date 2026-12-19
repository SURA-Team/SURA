"""Porta das unidades do gestor em Estrutura Organizacional (SPEC-038, D2; ADR-061).

`getOrganizationalManagerUnits` devolve os pares (propriedade, setor) de que a pessoa e gestor
organizacional, com os nomes e a fonte (`RN-ORG-113` a `RN-ORG-116`), e os principais de setor
que respondem a ela, por ser o responsavel principal da propriedade (DEC-093). Indisponivel:
`DependencyUnavailableError` (HTTP 503, *fail closed*).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ManagedUnitRef:
    """`ManagedUnit` ou `ManagedSectorManager` do contrato de Estrutura Organizacional.

    Com `only_user_id`, a pessoa e gestor so do principal daquele setor, e nao dos demais
    colaboradores dele (DEC-093).
    """

    property_id: str
    property_name: str
    sector_id: str
    sector_name: str
    source: str
    only_user_id: str | None = None

    def covers(self, user_id: str, property_id: str | None, sector_id: str | None) -> bool:
        """Se o colaborador, com o vinculo vigente nesse par, responde ao gestor."""

        return (
            self.property_id == property_id
            and self.sector_id == sector_id
            and self.only_user_id in (None, user_id)
        )


class ManagedUnits(Protocol):
    def units_of(self, user_id: str, correlation_id: str | None) -> tuple[ManagedUnitRef, ...]:
        """As unidades da pessoa, pelo nome da propriedade e do setor; vazia para quem nao e gestor."""
        ...
