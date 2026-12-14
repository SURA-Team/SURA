"""Repositorio PostgreSQL do historico da Estrutura Organizacional (SPEC-012, D3; ADR-058)."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import insert
from sqlalchemy.orm import Session

from org_api.domain.history import HistoryEntry
from org_api.infrastructure.database.models import StructureHistoryEntryModel


class PostgresHistoryRepository:
    """So insercao: o item nao e alterado nem excluido, e o banco recusa as duas (FR-003)."""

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
