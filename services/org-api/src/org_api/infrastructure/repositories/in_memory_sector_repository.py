"""Repositorio em memoria de setores, para testes e ambiente local."""

from __future__ import annotations

from org_api.application.ports.audit_repository import AuditRepository
from org_api.application.ports.sector_repository import SectorPage
from org_api.domain.audit import AuditEvent
from org_api.domain.sector import Sector


class InMemorySectorRepository:
    """Guarda os setores em dicionario, com a ordenacao da listagem."""

    def __init__(
        self,
        sectors: list[Sector] | None = None,
        audit_repository: AuditRepository | None = None,
    ) -> None:
        self._sectors: dict[str, Sector] = {}
        self._audit_repository = audit_repository
        for sector in sectors or []:
            self.save(sector)

    def save(self, sector: Sector, audit_event: AuditEvent | None = None) -> None:
        if audit_event is not None:
            if self._audit_repository is None:
                raise ValueError("Repositorio de auditoria nao configurado.")
            self._audit_repository.record(audit_event)

        self._sectors[sector.sector_id] = sector

    def get_by_id(self, sector_id: str) -> Sector | None:
        return self._sectors.get(sector_id)

    def get_by_normalized_name(self, normalized_name: str) -> Sector | None:
        for sector in self._sectors.values():
            if sector.normalized_name == normalized_name:
                return sector

        return None

    def list_page(self, offset: int, limit: int) -> SectorPage:
        ordered = sorted(self._sectors.values(), key=_listing_order)

        return SectorPage(
            items=tuple(ordered[offset : offset + limit]),
            total_items=len(ordered),
        )


def _listing_order(sector: Sector) -> tuple[bool, str, str]:
    return (not sector.is_active, sector.normalized_name, sector.sector_id)
