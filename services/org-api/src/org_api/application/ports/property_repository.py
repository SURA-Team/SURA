"""Port de persistencia de propriedades."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from org_api.domain.audit import AuditEvent
from org_api.domain.property import Property


@dataclass(frozen=True, slots=True)
class PropertyPage:
    """Fatia paginada de propriedades e o total de itens da colecao."""

    items: tuple[Property, ...]
    total_items: int


class PropertyRepository(Protocol):
    """Contrato de persistencia das propriedades.

    A listagem mostra primeiro as propriedades de situacao operacional e por ultimo as
    inativas (`RN-ORG-169`), em ordem de nome.
    """

    def save(self, prop: Property, audit_event: AuditEvent | None = None) -> None:
        """Grava a propriedade e, quando informado, o evento de auditoria da alteracao.

        Os dois sao gravados juntos ou nenhum e gravado: uma alteracao de cadastro nunca
        fica sem o evento de "Alteracoes de cadastro" do ADR-008.
        """
        ...

    def get_by_id(self, property_id: str) -> Property | None: ...

    def get_by_document(self, document: str) -> Property | None: ...

    def list_page(self, offset: int, limit: int) -> PropertyPage: ...

    def list_selectable(self) -> tuple[Property, ...]: ...
