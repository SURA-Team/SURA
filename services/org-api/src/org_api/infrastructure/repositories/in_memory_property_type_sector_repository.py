"""Repositorio em memoria dos setores por tipo de propriedade, para testes e ambiente local."""

from __future__ import annotations

from collections.abc import Callable
from threading import RLock
from typing import TYPE_CHECKING

from org_api.application.errors import PreconditionFailedError, UnknownSectorsError
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorsReplacement,
)
from org_api.domain.property import PropertyType
from org_api.domain.property_type_sectors import PropertyTypeSectors
from org_api.infrastructure.repositories.in_memory_property_sector_manager_repository import (
    InMemoryPropertySectorManagerRepository,
)
from org_api.infrastructure.repositories.in_memory_sector_repository import (
    InMemorySectorRepository,
)

if TYPE_CHECKING:
    from org_api.infrastructure.repositories.in_memory_property_repository import (
        InMemoryPropertyRepository,
    )


class InMemoryPropertyTypeSectorRepository:
    """Guarda a lista e a versao de cada tipo; a substituicao e atomica sob uma trava.

    Com `sectors`, a trava e a do repositorio de setores, e a substituicao confere de novo,
    sob ela, que os setores estao ativos (TASK-ORG-015). E o mesmo invariante do
    PostgreSQL: uma inativacao simultanea nao deixa setor inativo vinculado.

    Com `properties` e `sector_managers`, a retirada de um setor encerra os responsaveis
    dele nas propriedades do tipo, sob as duas travas (SPEC-009, research D7).
    """

    def __init__(
        self,
        sectors: InMemorySectorRepository | None = None,
        properties: InMemoryPropertyRepository | None = None,
        sector_managers: InMemoryPropertySectorManagerRepository | None = None,
    ) -> None:
        self._by_type: dict[PropertyType, PropertyTypeSectors] = {}
        self._sectors = sectors
        self._properties = properties
        self._sector_managers = sector_managers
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
        return self.replace_with_ended_managers(
            property_type, sector_ids, expected_version, before_commit
        ).sectors

    def replace_with_ended_managers(
        self,
        property_type: PropertyType,
        sector_ids: tuple[str, ...],
        expected_version: int,
        before_commit: Callable[[], None] | None = None,
    ) -> PropertyTypeSectorsReplacement:
        with self._lock:
            current = self.get(property_type)
            if current.version != expected_version:
                raise PreconditionFailedError

            self._ensure_active(sector_ids)
            replaced = current.replaced_by(sector_ids)
            removed = current.removed_in(sector_ids)
            if before_commit is not None:
                before_commit()
            if not removed or self._properties is None or self._sector_managers is None:
                self._by_type[property_type] = replaced
                return PropertyTypeSectorsReplacement(replaced)

            with self._sector_managers.lock:
                self._by_type[property_type] = replaced
                ended = self._sector_managers.end_where(
                    sector_ids=removed,
                    property_ids=[
                        prop.property_id for prop in self._properties.list_by_type(property_type)
                    ],
                )

            return PropertyTypeSectorsReplacement(replaced, ended)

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
