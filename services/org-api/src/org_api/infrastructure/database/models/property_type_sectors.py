"""Modelos SQLAlchemy dos setores vinculados a cada tipo de propriedade (ADR-017).

Uma tabela guarda os vinculos (tipo e setor, na ordem enviada) e outra guarda a versao
inteira da lista de cada tipo, que o `ETag` reflete. A `presence` do setor nao e
gravada: e calculada a partir destes vinculos.
"""

from __future__ import annotations

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from org_api.infrastructure.database.base import Base


class PropertyTypeSectorVersionModel(Base):
    """Versao da lista de setores de um tipo de propriedade."""

    __tablename__ = "property_type_sector_versions"

    property_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")


class PropertyTypeSectorModel(Base):
    """Vinculo de um setor a um tipo de propriedade."""

    __tablename__ = "property_type_sectors"

    property_type: Mapped[str] = mapped_column(String(32), primary_key=True)
    sector_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
