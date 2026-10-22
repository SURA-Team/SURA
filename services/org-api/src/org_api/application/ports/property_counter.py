"""Port que conta as propriedades por tipo, base do `propertiesCount` do setor (ADR-017)."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.property import PropertyType


class PropertyCounter(Protocol):
    """Informa quantas propriedades nao inativas existem de cada tipo.

    O setor esta presente em todas as propriedades dos tipos aos quais esta vinculado
    (ADR-017), entao o `propertiesCount` do setor e a soma das contagens desses tipos.
    """

    def count_by_type(self) -> dict[PropertyType, int]:
        """Propriedades ativas ou em implantacao de cada tipo; tipo sem nenhuma vale 0."""
        ...
