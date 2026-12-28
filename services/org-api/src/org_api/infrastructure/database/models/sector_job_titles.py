"""Modelos SQLAlchemy dos cargos vinculados a cada setor (TASK-ORG-010).

Uma tabela guarda os vinculos (setor e cargo, na ordem enviada) e outra guarda a versao
inteira da lista de cada setor, que o `ETag` reflete, no padrao do ADR-017.
"""

from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from org_api.infrastructure.database.base import Base


class SectorJobTitleVersionModel(Base):
    """Versao da lista de cargos de um setor; sem linha, a lista esta na versao 1."""

    __tablename__ = "sector_job_title_versions"

    sector_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "sectors.id",
            ondelete="RESTRICT",
            name="fk_sector_job_title_versions_sector_id_sectors",
        ),
        primary_key=True,
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")


class SectorJobTitleModel(Base):
    """Vinculo de um cargo do catalogo a um setor."""

    __tablename__ = "sector_job_titles"

    sector_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "sectors.id",
            ondelete="RESTRICT",
            name="fk_sector_job_titles_sector_id_sectors",
        ),
        primary_key=True,
    )
    job_title_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey(
            "job_titles.id",
            ondelete="RESTRICT",
            name="fk_sector_job_titles_job_title_id_job_titles",
        ),
        primary_key=True,
        index=True,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
