"""Port de persistencia dos responsaveis do setor na propriedade (SPEC-009, D1, D2 e D7)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.domain.property_sector_managers import (
    PropertySectorManagers,
    SectorManager,
)


@dataclass(frozen=True, slots=True)
class EndedSectorManagers:
    """Lista alterada por um encerramento automatico, para o evento
    `PropertySectorManagersEnded` (research D10): a lista anterior, a que ficou e a nova
    versao."""

    property_id: str
    sector_id: str
    previous: tuple[SectorManager, ...]
    remaining: tuple[SectorManager, ...]
    version: int


class PropertySectorManagerRepository(Protocol):
    """Guarda a lista e a versao de cada par propriedade e setor (research D1)."""

    def get(self, property_id: str, sector_id: str) -> PropertySectorManagers:
        """Lista vigente do par; sem linha de versao, a lista vazia na versao 1 (D2)."""
        ...

    def replace(
        self,
        property_id: str,
        sector_id: str,
        managers: Sequence[SectorManager],
        expected_version: int,
        history: HistoryWriter,
    ) -> PropertySectorManagers:
        """Substitui a lista completa numa transacao e sobe a versao.

        Na mesma transacao, grava os itens de `history(property_id, sector_id, anteriores,
        novos)` (SPEC-012, D3).

        Lanca PreconditionFailedError quando a versao gravada nao e `expected_version`,
        inclusive quando outra transacao cria antes a primeira linha de versao do par.
        Nada e aplicado parcialmente.
        """
        ...

    def lists_of_user(self, user_id: str) -> tuple[PropertySectorManagers, ...]:
        """As listas em que o usuario esta, para o efeito da transferencia e da inativacao
        (research D3)."""
        ...

    def lists_of_property(self, property_id: str) -> tuple[PropertySectorManagers, ...]:
        """As listas com responsavel nos setores da propriedade."""
        ...
