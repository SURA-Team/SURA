"""Modelo SQLAlchemy de setores.

`normalized_name` guarda o nome sem caixa e sem acento e e unico na tabela. Isso
protege a unicidade do `RN-ORG-67` tambem contra cadastros simultaneos, sem depender de
extensao do PostgreSQL para comparar sem acento.

`version` e a versao do setor do ADR-017, incrementada em toda escrita.

`presence` nao e uma coluna: pelo ADR-017 ela e derivada dos vinculos de setores por tipo
de propriedade e nunca e gravada no setor. Ate a integracao com esses vinculos, o dominio
lê o setor com `presence` vazia.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from org_api.domain.sector import Sector, SectorStatus, SectorType
from org_api.infrastructure.database.base import Base

# No PostgreSQL o codigo sai desta sequence, que nunca devolve um numero ja usado.
SECTOR_CODE_SEQUENCE_NAME = "sectors_code_seq"


class SectorModel(Base):
    """Tabela de setores."""

    __tablename__ = "sectors"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Unico na tabela, o que tambem protege o codigo contra cadastros simultaneos (`RN-ORG-66`).
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    @classmethod
    def create(cls, sector: Sector) -> SectorModel:
        # O codigo so e gravado no cadastro: update_from_domain nao o altera.
        model = cls(id=sector.sector_id, code=sector.code, created_at=sector.created_at)
        model.update_from_domain(sector)
        return model

    def update_from_domain(self, sector: Sector) -> None:
        self.name = sector.name
        self.normalized_name = sector.normalized_name
        self.type = sector.type.value
        self.status = sector.status.value
        self.updated_at = sector.updated_at
        self.version = sector.version

    def to_domain(self) -> Sector:
        return Sector(
            sector_id=self.id,
            code=self.code,
            name=self.name,
            type=SectorType(self.type),
            status=SectorStatus(self.status),
            presence=(),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            version=self.version,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
