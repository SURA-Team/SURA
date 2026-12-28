"""Port que lista as propriedades de um tipo, base da retirada de setor do tipo (ADR-017)."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.property import Property, PropertyType


class PropertiesOfType(Protocol):
    """Informa todas as propriedades de um tipo, inclusive as inativas.

    A retirada de um setor do tipo e recusada quando o setor tem usuarios ativos ou convites
    pendentes em qualquer propriedade do tipo (TASK-USER-012); por isso nenhuma situacao da
    propriedade e deixada de fora.
    """

    def list_by_type(self, property_type: PropertyType) -> tuple[Property, ...]:
        """Propriedades do tipo, por nome; tipo sem nenhuma devolve tupla vazia."""
        ...
