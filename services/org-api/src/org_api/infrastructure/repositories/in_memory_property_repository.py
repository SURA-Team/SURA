"""Repositorio em memoria de propriedades, para testes e ambiente local."""

from __future__ import annotations

from org_api.application.ports.audit_repository import AuditRepository
from org_api.application.ports.property_repository import PropertyPage
from org_api.domain.audit import AuditEvent
from org_api.domain.property import Property


class InMemoryPropertyRepository:
    """Guarda as propriedades em dicionario, com a ordenacao da listagem."""

    def __init__(
        self,
        properties: list[Property] | None = None,
        audit_repository: AuditRepository | None = None,
    ) -> None:
        self._properties: dict[str, Property] = {}
        self._audit_repository = audit_repository
        for prop in properties or []:
            self.save(prop)

    def save(self, prop: Property, audit_event: AuditEvent | None = None) -> None:
        if audit_event is not None:
            if self._audit_repository is None:
                raise ValueError("Repositorio de auditoria nao configurado.")
            self._audit_repository.record(audit_event)

        self._properties[prop.property_id] = prop

    def get_by_id(self, property_id: str) -> Property | None:
        return self._properties.get(property_id)

    def get_by_document(self, document: str) -> Property | None:
        for prop in self._properties.values():
            if prop.document == document:
                return prop

        return None

    def list_page(self, offset: int, limit: int) -> PropertyPage:
        ordered = sorted(self._properties.values(), key=_listing_order)

        return PropertyPage(
            items=tuple(ordered[offset : offset + limit]),
            total_items=len(ordered),
        )

    def list_selectable(self) -> tuple[Property, ...]:
        return tuple(
            prop
            for prop in sorted(self._properties.values(), key=_listing_order)
            if prop.accepts_new_links
        )


def _listing_order(prop: Property) -> tuple[bool, str, str]:
    return (prop.is_inactive, prop.data.name.casefold(), prop.property_id)
