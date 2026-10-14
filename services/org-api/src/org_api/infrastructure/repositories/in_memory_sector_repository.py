"""Repositorio em memoria de setores, para testes e ambiente local."""

from __future__ import annotations

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.sector_repository import SectorPage
from org_api.domain.sector import Sector


class InMemorySectorRepository:
    """Guarda os setores em dicionario, com a ordenacao da listagem."""

    def __init__(self, sectors: list[Sector] | None = None) -> None:
        self._sectors: dict[str, Sector] = {}
        for sector in sectors or []:
            self.save(sector)

    def save(self, sector: Sector) -> None:
        current = self._sectors.get(sector.sector_id)
        if current is not None and current.version != sector.version - 1:
            raise PreconditionFailedError

        self._sectors[sector.sector_id] = sector

    def get_by_id(self, sector_id: str) -> Sector | None:
        return self._sectors.get(sector_id)

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        for sector in self._sectors.values():
            if sector.normalized_name == normalized_name:
                return sector

        return None

    def list_page(self, offset: int, limit: int) -> SectorPage:
        ordered = sorted(
            (sector for sector in self._sectors.values() if sector.is_active),
            key=_listing_order,
        )

        return SectorPage(
            items=tuple(ordered[offset : offset + limit]),
            total_items=len(ordered),
        )


def _listing_order(sector: Sector) -> tuple[str, str]:
    return (sector.normalized_name, sector.sector_id)
