"""Operacoes internas aplicadas sobre os responsaveis, em memoria, para testes e
ambiente local (SPEC-013, T054)."""

from __future__ import annotations

from collections.abc import Sequence

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.property_manager_change_repository import (
    AppliedManagerChange,
    OperationAlreadyRecordedError,
)
from org_api.domain.property import Property
from org_api.infrastructure.repositories.in_memory_property_repository import (
    InMemoryPropertyRepository,
)


class InMemoryPropertyManagerChangeRepository:
    """Grava nas propriedades em memoria; confere todas as versoes antes de gravar."""

    def __init__(self, properties: InMemoryPropertyRepository) -> None:
        self._properties = properties
        self._records: dict[str, AppliedManagerChange] = {}

    def get(self, operation_id: str) -> AppliedManagerChange | None:
        return self._records.get(operation_id)

    def apply(self, record: AppliedManagerChange, properties: Sequence[Property]) -> None:
        if record.operation_id in self._records:
            raise OperationAlreadyRecordedError

        for prop in properties:
            stored = self._properties.get_by_id(prop.property_id)
            if stored is None or stored.version != prop.version - 1:
                raise PreconditionFailedError

        for prop in properties:
            self._properties.save(prop)
        self._records[record.operation_id] = record
