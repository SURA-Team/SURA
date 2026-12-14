"""Repositorio em memoria dos setores por tipo de propriedade, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from threading import RLock

from org_api.application.errors import PreconditionFailedError, UnknownSectorsError
from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors
from org_api.infrastructure.repositories.in_memory_sector_repository import (
    InMemorySectorRepository,
)


class InMemoryPropertyTypeSectorRepository:
    """Guarda a lista e a versao de cada tipo; a substituicao e atomica sob uma trava.

    Com `sectors`, a trava e a do repositorio de setores, e a substituicao confere de novo,
    sob ela, que os setores estao ativos (TASK-ORG-015). E o mesmo invariante do
    PostgreSQL: uma inativacao simultanea nao deixa setor inativo vinculado.
    """

    def __init__(self, sectors: InMemorySectorRepository | None = None) -> None:
        self._by_type: dict[PropertyType, PropertyTypeSectors] = {}
        self._sectors = sectors
        self._lock = sectors.lock if sectors is not None else RLock()

    def get(self, property_type: PropertyType) -> PropertyTypeSectors:
        return self._by_type.get(property_type, PropertyTypeSectors.empty(property_type))

    def replace(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
        before_commit: Callable[[], None] | None = None,
    ) -> PropertyTypeSectors:
        with self._lock:
            current = self.get(property_type)
            if current.version != expected_version:
                raise PreconditionFailedError

            self._ensure_active(sector_ids)
            replaced = current.replaced_by(sector_ids)
            if before_commit is not None:
                before_commit()
            self._by_type[property_type] = replaced

            return replaced

    def types_of_sector(self, sector_id: str) -> tuple[PropertyType, ...]:
        return tuple(
            property_type
            for property_type in PropertyType
            if sector_id in self.get(property_type).sector_ids
        )

    def _ensure_active(self, sector_ids: tuple[str, ...]) -> None:
        """Recusa setor inexistente ou inativo, sob a trava dos setores (TASK-ORG-015)."""

        if self._sectors is None:
            return

        found = self._sectors.get_by_ids(sector_ids)
        if any(
            sector_id not in found or not found[sector_id].is_active for sector_id in sector_ids
        ):
            raise UnknownSectorsError
