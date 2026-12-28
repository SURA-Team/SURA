"""Setores vinculados a um tipo de propriedade (ADR-017).

Os setores sao vinculados ao tipo de propriedade, e nao a uma propriedade: toda
propriedade de um tipo tem exatamente os setores desse tipo. A lista tem uma versao
inteira propria, separada da versao da propriedade, que sobe a cada substituicao.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from org_api.domain.property import PropertyType


def unique_in_order(sector_ids: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Trata a lista como conjunto: remove os repetidos e mantem a ordem do envio."""

    return tuple(dict.fromkeys(sector_ids))


@dataclass(frozen=True, slots=True)
class PropertyTypeSectors:
    """Lista de setores de um tipo de propriedade e a versao dela."""

    property_type: PropertyType
    sector_ids: tuple[str, ...]
    version: int = 1

    @classmethod
    def empty(cls, property_type: PropertyType) -> PropertyTypeSectors:
        """Tipo sem setor algum, na versao 1: estado valido, que antecede o primeiro vinculo."""

        return cls(property_type=property_type, sector_ids=())

    def replaced_by(self, sector_ids: tuple[str, ...] | list[str]) -> PropertyTypeSectors:
        """Retorna a lista substituida, sem repetidos, na versao seguinte."""

        return replace(
            self,
            sector_ids=unique_in_order(sector_ids),
            version=self.version + 1,
        )

    def removed_in(self, sector_ids: tuple[str, ...] | list[str]) -> tuple[str, ...]:
        """Setores que a lista atual tem e a nova lista retira."""

        kept = set(sector_ids)

        return tuple(sector_id for sector_id in self.sector_ids if sector_id not in kept)
