"""Modelo SQLAlchemy dos registros de arquivo.

Metadados e autorizacao dos arquivos vivem so no banco do Servico de Arquivos
(ADR-001 e secao 6.2 do HLD geral); o binario fica no armazenamento compativel com S3.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import BigInteger, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from files_api.domain.file import FileContentType, FilePurpose, FileRecord, FileStatus
from files_api.infrastructure.database.base import Base


class FileModel(Base):
    """Tabela de registros de arquivo."""

    __tablename__ = "files"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    content_type: Mapped[str] = mapped_column(String(32), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    uploaded_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    @classmethod
    def create(cls, record: FileRecord) -> FileModel:
        model = cls(
            id=record.file_id,
            content_type=record.content_type.value,
            size_bytes=record.size_bytes,
            purpose=record.purpose.value,
            storage_key=record.storage_key,
            uploaded_by_id=record.uploaded_by_id,
            uploaded_at=record.uploaded_at,
        )
        model.update_from_domain(record)
        return model

    def update_from_domain(self, record: FileRecord) -> None:
        # Tipo, tamanho, finalidade, chave e responsavel sao imutaveis depois da criacao.
        self.name = record.name
        self.status = record.status.value
        self.updated_at = record.updated_at

    def to_domain(self) -> FileRecord:
        return FileRecord(
            file_id=self.id,
            content_type=FileContentType(self.content_type),
            size_bytes=self.size_bytes,
            purpose=FilePurpose(self.purpose),
            status=FileStatus(self.status),
            storage_key=self.storage_key,
            uploaded_by_id=self.uploaded_by_id,
            uploaded_at=_ensure_aware_utc(self.uploaded_at),
            updated_at=_ensure_aware_utc(self.updated_at),
            name=self.name,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
