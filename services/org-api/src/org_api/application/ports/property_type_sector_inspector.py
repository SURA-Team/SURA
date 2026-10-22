"""Port que informa o que impede a retirada de setores de um tipo de propriedade.

A retirada de um setor e recusada quando ele tem usuarios ativos ou convites pendentes
em qualquer propriedade do tipo (ADR-017, `SECTOR_HAS_LINKED_USERS`). Essas contagens
pertencem ao Servico de Usuarios (ADR-001), que as entrega em `countSectorUserLinks`
(TASK-USER-012).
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
        """Os setores, entre os que serao retirados, que impedem a retirada.

        Lanca SectorLinkCountUnavailableError quando as contagens nao podem ser obtidas.
        """
        ...


class NoPropertyTypeSectorInspector:
    """Informa que nenhum setor tem vinculos.

    Padrao do `PropertyTypeSectorService` quando nenhum inspetor e informado, como nos
    testes de unidade. A API liga o inspetor do Servico de Usuarios (TASK-USER-012).
    """

    def inspect_removal(
        self,
        property_type: PropertyType,
        sector_ids: Sequence[str],
    ) -> tuple[BlockedSector, ...]:
        del property_type, sector_ids
        return ()
