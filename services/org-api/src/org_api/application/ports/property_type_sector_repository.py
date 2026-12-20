"""Port de persistencia dos setores vinculados a cada tipo de propriedade."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors


@dataclass(frozen=True, slots=True)
class PropertyTypeSectorsReplacement:
    """Lista nova do tipo e as listas de responsaveis encerradas pela retirada de setores."""

    sectors: PropertyTypeSectors
    ended_sector_managers: tuple[EndedSectorManagers, ...] = ()


class PropertyTypeSectorRepository(Protocol):
    """Guarda a lista de setores e a versao de cada tipo de propriedade (ADR-017)."""

    def get(self, property_type: PropertyType) -> PropertyTypeSectors:
        """Lista vigente do tipo; sem vinculo algum, a lista vazia na versao 1."""
        ...

    def replace(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> PropertyTypeSectors:
        """Substitui a lista completa em uma unica operacao e sobe a versao.

        Lanca PreconditionFailedError quando a versao gravada nao e `expected_version`,
        isto e, quando outra substituicao aconteceu desde a leitura. Nada e aplicado
        parcialmente. Encerra os responsaveis dos setores retirados como
        `replace_with_ended_managers`.

        `before_commit` roda depois da gravacao e antes da confirmacao, com a lista
        bloqueada; se ele lancar, nada e gravado (SPEC-010, D1).
        """
        ...

    def replace_with_ended_managers(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
        history: HistoryWriter,
        before_commit: Callable[[], None] | None = None,
    ) -> PropertyTypeSectorsReplacement:
        """`replace`, devolvendo tambem as listas de responsaveis encerradas.

        Na mesma transacao, o setor retirado do tipo perde os responsaveis em todas as
        propriedades do tipo, com as versoes das listas incrementadas: se voltar ao tipo,
        comeca sem responsavel (SPEC-009, research D7). `before_commit` age como em
        `replace` e roda depois do encerramento dos responsaveis.

        Tambem na mesma transacao, grava os itens de `history(property_type,
        propriedades do tipo, setores anteriores, setores novos, tipos anteriores de cada
        setor incluido ou retirado, listas encerradas)` (SPEC-012, D6).
        """
        ...

    def managers_of_sectors(
        self, property_type: PropertyType, sector_ids: tuple[str, ...]
    ) -> tuple[str, ...]:
        """Responsaveis desses setores nas propriedades do tipo, sem repetir.

        Lidos antes da substituicao, para obter os nomes fora da transacao (SPEC-012, D3).
        """
        ...

    def types_of_sector(self, sector_id: str) -> tuple[PropertyType, ...]:
        """Tipos de propriedade aos quais o setor esta vinculado: a base da `presence`."""
        ...
