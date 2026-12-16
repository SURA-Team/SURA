"""Modelos SQLAlchemy dos responsaveis da propriedade (SPEC-013, ADR-040).

`property_managers` guarda so os responsaveis em vigor; o encerramento fica no historico
da propriedade e na auditoria (research D2). `property_manager_changes` guarda o
resultado das operacoes internas de transferencia e inativacao, para a idempotencia
(research D5). Nenhum dado de usuario e guardado alem do identificador (principio III).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column

from org_api.infrastructure.database.base import Base


class PropertyManagerModel(Base):
    """Responsavel em vigor de uma propriedade, principal ou adicional."""

    __tablename__ = "property_managers"
    __table_args__ = (
        # No maximo um principal por propriedade; as demais regras ficam no dominio.
        Index(
            "uq_property_managers_primary",
            "property_id",
            unique=True,
            postgresql_where=text("is_primary"),
            sqlite_where=text("is_primary"),
        ),
    )

    property_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "properties.id",
            name="fk_property_managers_property_id_properties",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )
    # Identificador do Servico de Usuarios, sem chave estrangeira entre bancos (ADR-001).
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PropertyManagerChangeModel(Base):
    """Operacao interna ja aplicada, com o resultado devolvido nas repeticoes."""

    __tablename__ = "property_manager_changes"

    # `transferId` ou `inactivationId` do Servico de Usuarios.
    operation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    result: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
