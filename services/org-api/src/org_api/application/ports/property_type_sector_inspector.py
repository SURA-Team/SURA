"""Port que informa o que impede a retirada de setores de um tipo de propriedade.

A retirada de um setor e recusada quando ele tem usuarios ativos ou convites pendentes
em qualquer propriedade do tipo (ADR-017, `SECTOR_HAS_LINKED_USERS`). Essas contagens
pertencem ao Servico de Usuarios (ADR-001) e o contrato de Usuarios ainda nao as traz por
setor e por propriedade.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from org_api.domain.property import PropertyType


@dataclass(frozen=True, slots=True)
class BlockingProperty:
    """Propriedade em que o setor tem usuarios ou convites, com as contagens."""

    property_id: str
    name: str
    linked_users_count: int
    pending_invitations_count: int


@dataclass(frozen=True, slots=True)
class BlockedSector:
    """Setor cuja retirada foi bloqueada, com as propriedades que bloquearam."""

    sector_id: str
    name: str
    properties: tuple[BlockingProperty, ...]


class PropertyTypeSectorInspector(Protocol):
    def inspect_removal(
        self,
        property_type: PropertyType,
        sector_ids: Sequence[str],
    ) -> tuple[BlockedSector, ...]:
        """Os setores, entre os que serao retirados, que impedem a retirada."""
        ...


class NoPropertyTypeSectorInspector:
    """Informa que nenhum setor tem vinculos, enquanto nao ha fonte real dos dados.

    PENDENTE: ligar ao Servico de Usuarios quando o contrato contar usuarios e convites
    por setor e por propriedade. Ate la, a retirada nao e bloqueada por usuarios.
    """

    def inspect_removal(
        self,
        property_type: PropertyType,
        sector_ids: Sequence[str],
    ) -> tuple[BlockedSector, ...]:
        del property_type, sector_ids
        return ()
