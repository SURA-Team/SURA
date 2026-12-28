"""Modelo SQLAlchemy do historico da Estrutura Organizacional (SPEC-012, D1; ADR-058).

Uma tabela so para os quatro historicos, so de insercao e leitura: no PostgreSQL, a
migration revoga a alteracao e a exclusao e cria os gatilhos que as recusam. Nao ha chave
estrangeira, porque o item sobrevive a exclusao do cargo (`RN-ORG-157`).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    Identity,
    Index,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryOrigin,
)
from org_api.domain.scope import HistoryTarget
from org_api.infrastructure.database.base import Base


def _one_of(column: str, values: Iterable[Enum]) -> str:
    return f"{column} IN ({', '.join(f"'{item.value}'" for item in values)})"


# Cada tipo de item preenche so a chave do registro dele.
_TARGET_KEYS = (
    "(target_type = 'property' AND property_id IS NOT NULL"
    " AND sector_id IS NULL AND job_title_id IS NULL)"
    " OR (target_type = 'sector' AND sector_id IS NOT NULL"
    " AND property_id IS NULL AND job_title_id IS NULL)"
    " OR (target_type = 'propertySector' AND property_id IS NOT NULL"
    " AND sector_id IS NOT NULL AND job_title_id IS NULL)"
    " OR (target_type = 'jobTitle' AND job_title_id IS NOT NULL"
    " AND property_id IS NULL AND sector_id IS NULL)"
)


def _target_index(name: str, target: HistoryTarget, *keys: str) -> Index:
    """Indice parcial do tipo, na ordem da consulta: do mais novo para o mais antigo."""

    condition = text(f"target_type = '{target.value}'")

    return Index(
        name,
        *keys,
        text("occurred_at DESC"),
        text("sequence DESC"),
        postgresql_where=condition,
        sqlite_where=condition,
    )


class StructureHistoryEntryModel(Base):
    """Item do historico de propriedade, setor, setor na propriedade ou cargo."""

    __tablename__ = "structure_history_entries"
    __table_args__ = (
        CheckConstraint(
            _one_of("target_type", HistoryTarget), name="ck_structure_history_entries_target_type"
        ),
        CheckConstraint(
            _one_of("action", HistoryAction), name="ck_structure_history_entries_action"
        ),
        CheckConstraint(
            _one_of("origin", HistoryOrigin), name="ck_structure_history_entries_origin"
        ),
        CheckConstraint(_TARGET_KEYS, name="ck_structure_history_entries_target_keys"),
        _target_index(
            "ix_structure_history_entries_property", HistoryTarget.PROPERTY, "property_id"
        ),
        _target_index("ix_structure_history_entries_sector", HistoryTarget.SECTOR, "sector_id"),
        _target_index(
            "ix_structure_history_entries_property_sector",
            HistoryTarget.PROPERTY_SECTOR,
            "property_id",
            "sector_id",
        ),
        _target_index(
            "ix_structure_history_entries_job_title", HistoryTarget.JOB_TITLE, "job_title_id"
        ),
    )

    # Ordem de gravacao, gerada pelo banco; desempata o mesmo instante e nao sai na API. O
    # SQLite dos testes so gera valor para chave `INTEGER`.
    sequence: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer(), "sqlite"), Identity(always=True), primary_key=True
    )
    id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    property_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sector_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    job_title_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    origin: Mapped[str | None] = mapped_column(String(64), nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    # Nome no momento da alteracao; nulo quando nao foi possivel obte-lo (FR-014).
    actor_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    changes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False
    )
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    @staticmethod
    def values_of(entry: HistoryEntry) -> dict[str, Any]:
        """Colunas do item, para a insercao em lote; `sequence` e do banco."""

        return {
            "id": entry.entry_id,
            "target_type": entry.target.value,
            "property_id": entry.property_id,
            "sector_id": entry.sector_id,
            "job_title_id": entry.job_title_id,
            "action": entry.action.value,
            "origin": entry.origin.value if entry.origin is not None else None,
            "occurred_at": entry.occurred_at,
            "actor_id": entry.actor.id,
            "actor_name": entry.actor.name,
            "changes": [change.to_dict() for change in entry.changes],
            "reason": entry.reason,
        }

    def to_domain(self) -> HistoryEntry:
        return HistoryEntry(
            entry_id=self.id,
            target=HistoryTarget(self.target_type),
            action=HistoryAction(self.action),
            occurred_at=_ensure_aware_utc(self.occurred_at),
            actor=HistoryActor(self.actor_id, self.actor_name),
            changes=tuple(FieldChange.from_dict(item) for item in self.changes),
            origin=HistoryOrigin(self.origin) if self.origin is not None else None,
            reason=self.reason,
            property_id=self.property_id,
            sector_id=self.sector_id,
            job_title_id=self.job_title_id,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
