"""Repositorio em memoria dos setores por tipo de propriedade, para testes e ambiente local."""

from __future__ import annotations

from threading import Lock

from org_api.application.errors import PreconditionFailedError
from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors


class InMemoryPropertyTypeSectorRepository:
    """Guarda a lista e a versao de cada tipo; a substituicao e atomica sob um Lock."""

    def __init__(self) -> None:
        self._by_type: dict[PropertyType, PropertyTypeSectors] = {}
        self._lock = Lock()

    def get(self, property_type: PropertyType) -> PropertyTypeSectors:
        return self._by_type.get(property_type, PropertyTypeSectors.empty(property_type))

    def replace(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
    ) -> PropertyTypeSectors:
        with self._lock:
            current = self.get(property_type)
            if current.version != expected_version:
                raise PreconditionFailedError

            replaced = current.replaced_by(sector_ids)
            self._by_type[property_type] = replaced

            return replaced

    def types_of_sector(self, sector_id: str) -> tuple[PropertyType, ...]:
        return tuple(
            property_type
            for property_type in PropertyType
            if sector_id in self.get(property_type).sector_ids
        )
