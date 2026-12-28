"""Port que informa o que impede a retirada de setores de um tipo de propriedade.

A retirada de um setor e recusada quando ele tem usuarios ativos em qualquer propriedade do
tipo (ADR-017 e ADR-052, `SECTOR_HAS_LINKED_USERS`); os convites pendentes nao impedem e sao
informados a parte (SPEC-010). Essas contagens pertencem ao Servico de Usuarios (ADR-001), que
as entrega em `countSectorUserLinks` (TASK-USER-012).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from org_api.domain.property import PropertyType


@dataclass(frozen=True, slots=True)
class BlockingProperty:
    """Propriedade em que o setor tem usuarios ativos, com as contagens."""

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


@dataclass(frozen=True, slots=True)
class SectorRemovalLinks:
    """Vinculos dos setores retirados nas propriedades do tipo.

    `pending_invitations_count` soma os convites de todos os pares de setor retirado e
    propriedade do tipo, inclusive os que nao aparecem em `blocked` (SPEC-010, D4).
    `property_ids` sao as propriedades do tipo conferidas, o alcance do cancelamento dos
    convites; vazio quando o tipo nao tem propriedade (SPEC-010, D21).
    """

    blocked: tuple[BlockedSector, ...] = ()
    pending_invitations_count: int = 0
    property_ids: tuple[str, ...] = ()


class PropertyTypeSectorInspector(Protocol):
    def inspect_removal(
        self,
        property_type: PropertyType,
        sector_ids: Sequence[str],
    ) -> SectorRemovalLinks:
        """Os setores que impedem a retirada e o total de convites dos retirados.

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
    ) -> SectorRemovalLinks:
        del property_type, sector_ids
        return SectorRemovalLinks()
