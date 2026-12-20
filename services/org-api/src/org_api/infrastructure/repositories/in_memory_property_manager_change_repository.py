"""Operacoes internas aplicadas sobre os responsaveis, em memoria, para testes e
ambiente local (SPEC-013, T054)."""

from __future__ import annotations

from collections.abc import Sequence
from contextlib import nullcontext

from org_api.application.errors import PreconditionFailedError
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.property_manager_change_repository import (
    AppliedManagerChange,
    OperationAlreadyRecordedError,
)
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.domain.property import Property
from org_api.domain.property_sector_managers import PropertySectorManagers
from org_api.infrastructure.repositories.in_memory_property_repository import (
    InMemoryPropertyRepository,
)


class InMemoryPropertyManagerChangeRepository:
    """Grava nas propriedades em memoria; confere todas as versoes antes de gravar.

    As listas do setor vao para o armazenamento ligado as propriedades
    (`InMemoryPropertyRepository.sector_managers`), sob a trava dele (SPEC-009, D3).
    """

    def __init__(self, properties: InMemoryPropertyRepository) -> None:
        self._properties = properties
        self._records: dict[str, AppliedManagerChange] = {}

    def get(self, operation_id: str) -> AppliedManagerChange | None:
        return self._records.get(operation_id)

    def apply(
        self,
        record: AppliedManagerChange,
        properties: Sequence[Property],
        history: HistoryWriter,
        sector_lists: Sequence[PropertySectorManagers] = (),
    ) -> None:
        sector_managers = self._properties.sector_managers
        if sector_lists and sector_managers is None:
            raise PreconditionFailedError

        with sector_managers.lock if sector_managers is not None else nullcontext():
            if record.operation_id in self._records:
                raise OperationAlreadyRecordedError

            for prop in properties:
                stored = self._properties.get_by_id(prop.property_id)
                if stored is None or stored.version != prop.version - 1:
                    raise PreconditionFailedError
            for item in sector_lists:
                assert sector_managers is not None
                if sector_managers.get(item.property_id, item.sector_id).version != item.version - 1:
                    raise PreconditionFailedError

            changed = [(self._properties.write(prop), prop) for prop in properties]
            previous_lists = (
                sector_managers.write_lists(sector_lists)
                if sector_lists and sector_managers is not None
                else ()
            )
            self._records[record.operation_id] = record
            self._properties.history.append(
                None,
                history(
                    changed,
                    [
                        EndedSectorManagers(
                            item.property_id,
                            item.sector_id,
                            before.managers,
                            item.managers,
                            item.version,
                        )
                        for before, item in zip(previous_lists, sector_lists, strict=True)
                    ],
                ),
            )
