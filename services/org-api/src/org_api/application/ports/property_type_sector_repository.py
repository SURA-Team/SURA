"""Port de persistencia dos setores vinculados a cada tipo de propriedade."""

from __future__ import annotations

from typing import Protocol

from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors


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
    ) -> PropertyTypeSectors:
        """Substitui a lista completa em uma unica operacao e sobe a versao.

        Lanca PreconditionFailedError quando a versao gravada nao e `expected_version`,
        isto e, quando outra substituicao aconteceu desde a leitura. Nada e aplicado
        parcialmente.
        """
        ...

    def types_of_sector(self, sector_id: str) -> tuple[PropertyType, ...]:
        """Tipos de propriedade aos quais o setor esta vinculado: a base da `presence`."""
        ...
