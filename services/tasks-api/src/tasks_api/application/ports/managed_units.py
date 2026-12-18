"""Porta das unidades do gestor em Estrutura Organizacional (SPEC-038, D2; ADR-061).

`getUserManagedUnits` devolve os pares (propriedade, setor) de que a pessoa e gestor
organizacional, com os nomes e a fonte (`RN-ORG-113` a `RN-ORG-116`). Indisponivel:
`DependencyUnavailableError` (HTTP 503, *fail closed*).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class ManagedUnitRef:
    """`ManagedUnit` do contrato de Estrutura Organizacional."""

    property_id: str
    property_name: str
    sector_id: str
    sector_name: str
    source: str


class ManagedUnits(Protocol):
    def units_of(self, user_id: str, correlation_id: str | None) -> tuple[ManagedUnitRef, ...]:
        """As unidades da pessoa, na ordem de Estrutura; vazia para quem nao e gestor."""
        ...
