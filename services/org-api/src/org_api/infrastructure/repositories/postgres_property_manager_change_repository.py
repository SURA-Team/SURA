"""Operacoes internas aplicadas sobre os responsaveis, no PostgreSQL (SPEC-013, T054)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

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
from org_api.infrastructure.database.models import PropertyManagerChangeModel
from org_api.infrastructure.repositories.postgres_history_repository import (
    PostgresHistoryRepository,
)
from org_api.infrastructure.repositories.postgres_property_repository import (
    save_property,
)
from org_api.infrastructure.repositories.postgres_property_sector_manager_repository import (
    write_sector_lists,
)


class PostgresPropertyManagerChangeRepository:
    """Aplica a mudanca das propriedades e grava a chave na mesma transacao (research D5)."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, operation_id: str) -> AppliedManagerChange | None:
        with self._session_factory() as session:
            model = session.get(PropertyManagerChangeModel, operation_id)
            return _to_record(model) if model is not None else None

    def apply(
        self,
        record: AppliedManagerChange,
        properties: Sequence[Property],
        history: HistoryWriter,
        sector_lists: Sequence[PropertySectorManagers] = (),
    ) -> None:
        try:
            with self._session_factory.begin() as session:
                # A chave vem primeiro: uma chamada simultanea com a mesma chave para aqui,
                # antes de bloquear as propriedades.
                session.add(
                    PropertyManagerChangeModel(
                        operation_id=record.operation_id,
                        user_id=record.user_id,
                        kind=record.kind,
                        request_hash=record.request_hash,
                        result=record.result,
                        created_at=record.created_at,
                    )
                )
                session.flush()
                changed = [(save_property(session, prop), prop) for prop in properties]
                # A saida do usuario das listas do setor, na mesma transacao (SPEC-009, D3).
                previous_lists = write_sector_lists(session, sector_lists)
                ended = [
                    EndedSectorManagers(
                        item.property_id, item.sector_id, before, item.managers, item.version
                    )
                    for before, item in zip(previous_lists, sector_lists, strict=True)
                ]
                PostgresHistoryRepository.append(session, history(changed, ended))
        except IntegrityError as exc:
            if self.get(record.operation_id) is not None:
                raise OperationAlreadyRecordedError from exc
            raise


def _to_record(model: PropertyManagerChangeModel) -> AppliedManagerChange:
    created_at = model.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=UTC)

    return AppliedManagerChange(
        operation_id=model.operation_id,
        user_id=model.user_id,
        kind=model.kind,
        request_hash=model.request_hash,
        result=dict(model.result),
        created_at=created_at.astimezone(UTC),
    )
