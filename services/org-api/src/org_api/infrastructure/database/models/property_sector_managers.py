"""Modelos SQLAlchemy dos responsaveis do setor na propriedade (SPEC-009, research D1).

Uma tabela guarda a versao da lista de cada par propriedade e setor, que o `ETag`
reflete, e outra guarda os responsaveis em vigor, um por linha. A linha de versao nasce na
primeira troca do par; antes dela, a lista esta vazia na versao 1 (research D2). O
encerramento nao fica aqui: vai para o evento de auditoria (research D10).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from org_api.infrastructure.database.base import Base


class PropertySectorManagerVersionModel(Base):
    """Versao da lista de responsaveis de um setor numa propriedade."""

    __tablename__ = "property_sector_manager_versions"

    property_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "properties.id",
            name="fk_property_sector_manager_versions_property_id_properties",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )
    sector_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "sectors.id",
            name="fk_property_sector_manager_versions_sector_id_sectors",
            ondelete="RESTRICT",
        ),
        primary_key=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)


class PropertySectorManagerModel(Base):
    """Responsavel em vigor do setor na propriedade, principal ou adicional."""

    __tablename__ = "property_sector_managers"
    __table_args__ = (
        ForeignKeyConstraint(
            ["property_id", "sector_id"],
            [
                "property_sector_manager_versions.property_id",
                "property_sector_manager_versions.sector_id",
            ],
            name="fk_property_sector_managers_versions",
            ondelete="CASCADE",
        ),
        # No maximo um principal por par; as demais regras ficam no dominio.
        Index(
            "ux_property_sector_managers_primary",
            "property_id",
            "sector_id",
            unique=True,
            postgresql_where=text("is_primary"),
            sqlite_where=text("is_primary"),
        ),
    )

    property_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    sector_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Identificador do Servico de Usuarios, sem chave estrangeira entre bancos (ADR-001). O
    # indice serve ao efeito da transferencia e da inativacao, que busca o usuario (D3).
    user_id: Mapped[str] = mapped_column(String(64), primary_key=True, index=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    assigned_by: Mapped[str] = mapped_column(String(64), nullable=False)
