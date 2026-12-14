"""Repositorio PostgreSQL do historico da Estrutura Organizacional (SPEC-012, D3, D8 e D9;
ADR-058)."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import ColumnElement, and_, func, insert, literal, or_, select, tuple_
from sqlalchemy.orm import Session, sessionmaker

from org_api.application.pagination import Slice
from org_api.application.ports.history_repository import (
    HistoryBlock,
    HistoryPosition,
    HistoryQuery,
    HistoryTotals,
)
from org_api.domain.history import HistoryEntry
from org_api.domain.scope import HistoryTarget
from org_api.infrastructure.database.models import StructureHistoryEntryModel

_NEWEST_FIRST = (
    StructureHistoryEntryModel.occurred_at.desc(),
    StructureHistoryEntryModel.sequence.desc(),
)


class PostgresHistoryRepository:
    """So insercao e leitura: o item nao e alterado nem excluido, e o banco recusa as duas
    (FR-003)."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def append(transaction: Session, entries: Sequence[HistoryEntry]) -> None:
        """Insere os itens em lote na sessao de quem grava a alteracao, sem commit.

        Estatico para os outros repositorios chamarem com a propria sessao, como
        `write_sector_lists`.
        """

        if not entries:
            return

        transaction.execute(
            insert(StructureHistoryEntryModel),
            [StructureHistoryEntryModel.values_of(entry) for entry in entries],
        )

    def list_page(self, query: HistoryQuery, offset: int, limit: int) -> Slice[HistoryEntry]:
        conditions = _conditions(query)

        with self._session_factory() as session:
            total_items = session.scalar(
                select(func.count()).select_from(StructureHistoryEntryModel).where(*conditions)
            )
            models = session.scalars(
                select(StructureHistoryEntryModel)
                .where(*conditions)
                .order_by(*_NEWEST_FIRST)
                .offset(offset)
                .limit(limit)
            ).all()

            return Slice(
                items=tuple(model.to_domain() for model in models),
                total_items=total_items or 0,
            )

    def totals(self, query: HistoryQuery) -> HistoryTotals:
        # Uma linha por campo alterado, e uma para o item sem campos (D9).
        rows = func.greatest(1, func.jsonb_array_length(StructureHistoryEntryModel.changes))

        with self._session_factory() as session:
            items, total_rows, last_sequence = session.execute(
                select(
                    func.count(),
                    func.coalesce(func.sum(rows), 0),
                    func.max(StructureHistoryEntryModel.sequence),
                ).where(*_conditions(query))
            ).one()

        return HistoryTotals(items=items, rows=int(total_rows), last_sequence=last_sequence)

    def read_block(
        self,
        query: HistoryQuery,
        limit: int,
        after: HistoryPosition | None = None,
        last_sequence: int | None = None,
    ) -> HistoryBlock:
        conditions = _conditions(query)
        if after is not None:
            conditions.append(
                tuple_(StructureHistoryEntryModel.occurred_at, StructureHistoryEntryModel.sequence)
                < tuple_(literal(after.occurred_at), literal(after.sequence))
            )
        if last_sequence is not None:
            conditions.append(StructureHistoryEntryModel.sequence <= last_sequence)

        with self._session_factory() as session:
            models = session.scalars(
                select(StructureHistoryEntryModel)
                .where(*conditions)
                .order_by(*_NEWEST_FIRST)
                .limit(limit)
            ).all()

        last = models[-1] if len(models) == limit else None

        return HistoryBlock(
            entries=tuple(model.to_domain() for model in models),
            next_after=HistoryPosition(last.occurred_at, last.sequence) if last else None,
        )


def _conditions(query: HistoryQuery) -> list[ColumnElement[bool]]:
    conditions = [_belongs(query)]
    wanted = query.filter
    if wanted.occurred_from is not None:
        conditions.append(StructureHistoryEntryModel.occurred_at >= wanted.occurred_from)
    if wanted.occurred_to is not None:
        conditions.append(StructureHistoryEntryModel.occurred_at <= wanted.occurred_to)
    if wanted.actions:
        conditions.append(
            StructureHistoryEntryModel.action.in_([action.value for action in wanted.actions])
        )

    return conditions


def _belongs(query: HistoryQuery) -> ColumnElement[bool]:
    model = StructureHistoryEntryModel
    if query.target is HistoryTarget.PROPERTY:
        return and_(_is(HistoryTarget.PROPERTY), model.property_id == query.property_id)
    if query.target is HistoryTarget.JOB_TITLE:
        return and_(_is(HistoryTarget.JOB_TITLE), model.job_title_id == query.job_title_id)

    of_sector = and_(_is(HistoryTarget.SECTOR), model.sector_id == query.sector_id)
    if query.target is HistoryTarget.SECTOR:
        return of_sector

    return or_(
        of_sector,
        and_(
            _is(HistoryTarget.PROPERTY_SECTOR),
            model.property_id == query.property_id,
            model.sector_id == query.sector_id,
        ),
    )


def _is(target: HistoryTarget) -> ColumnElement[bool]:
    """O tipo vai escrito no SQL, e nao como parametro: num plano generico, o PostgreSQL nao
    usaria o indice parcial do tipo."""

    return StructureHistoryEntryModel.target_type == literal(target.value, literal_execute=True)
