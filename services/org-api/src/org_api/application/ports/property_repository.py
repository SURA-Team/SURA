"""Port de persistencia de propriedades."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from org_api.domain.property import Property


@dataclass(frozen=True, slots=True)
class PropertyPage:
    """Fatia paginada de propriedades e o total de itens da colecao."""

    items: tuple[Property, ...]
    total_items: int


class PropertyRepository(Protocol):
    """Persistencia das propriedades; a listagem omite as inativas e ordena por nome (`RN-ORG-169`)."""

    def save(self, prop: Property) -> None:
        """Grava a propriedade.

        Lanca PreconditionFailedError quando a propriedade gravada nao esta na versao
        anterior a da recebida, isto e, quando outra escrita aconteceu desde a leitura
        (ADR-017). A propriedade nova nao tem versao anterior.
        """
        ...

    def get_by_id(self, property_id: str) -> Property | None: ...

    def get_by_document(self, document: str) -> Property | None: ...

    def list_page(self, offset: int, limit: int) -> PropertyPage: ...

    def list_selectable(self) -> tuple[Property, ...]: ...
