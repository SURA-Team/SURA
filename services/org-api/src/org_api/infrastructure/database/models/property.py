"""Modelo SQLAlchemy de propriedades.

Os dados de propriedade vivem so no banco de Estrutura Organizacional (ADR-001). O
CNPJ e unico na tabela, o que tambem protege a unicidade contra cadastros simultaneos.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from org_api.domain.property import Property, PropertyData, PropertyStatus, PropertyType
from org_api.domain.property_managers import PropertyManagerAssignment
from org_api.domain.search_text import normalize_search_text
from org_api.infrastructure.database.base import Base

# No PostgreSQL o codigo sai desta sequence, que nunca devolve um numero ja usado.
PROPERTY_CODE_SEQUENCE_NAME = "properties_code_seq"


class PropertyModel(Base):
    """Tabela de propriedades."""

    __tablename__ = "properties"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    # Unico na tabela, o que tambem protege o codigo contra cadastros simultaneos (`RN-ORG-02`).
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    # Nome sem caixa e sem acento, para a busca por nome (TASK-ORG-011).
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False)
    document: Mapped[str] = mapped_column(String(14), nullable=False, unique=True)
    type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    state_code: Mapped[str] = mapped_column(String(2), nullable=False)
    city: Mapped[str] = mapped_column(String(255), nullable=False)
    zip_code: Mapped[str] = mapped_column(String(16), nullable=False)
    address_line: Mapped[str] = mapped_column(String(500), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(254), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    photo_file_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    photo_description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    @classmethod
    def create(cls, prop: Property) -> PropertyModel:
        # O codigo so e gravado no cadastro: update_from_domain nao o altera.
        model = cls(id=prop.property_id, code=prop.code, created_at=prop.created_at)
        model.update_from_domain(prop)
        return model

    def update_from_domain(self, prop: Property) -> None:
        data = prop.data
        self.name = data.name
        self.normalized_name = normalize_search_text(data.name)
        self.document = data.document
        self.type = data.type.value
        self.status = data.status.value
        self.state_code = data.state_code
        self.city = data.city
        self.zip_code = data.zip_code
        self.address_line = data.address_line
        self.phone = data.phone
        self.email = data.email
        self.notes = data.notes
        self.photo_file_id = data.photo_file_id
        self.photo_description = data.photo_description
        self.version = prop.version
        self.updated_at = prop.updated_at

    def to_domain(self, managers: tuple[PropertyManagerAssignment, ...] = ()) -> Property:
        # Os responsaveis ficam em `property_managers` e chegam do repositorio (SPEC-013).
        return Property(
            property_id=self.id,
            code=self.code,
            data=PropertyData(
                name=self.name,
                document=self.document,
                type=PropertyType(self.type),
                status=PropertyStatus(self.status),
                state_code=self.state_code,
                city=self.city,
                zip_code=self.zip_code,
                address_line=self.address_line,
                managers=managers,
                phone=self.phone,
                email=self.email,
                notes=self.notes,
                photo_file_id=self.photo_file_id,
                photo_description=self.photo_description,
            ),
            created_at=_ensure_aware_utc(self.created_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            version=self.version,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
