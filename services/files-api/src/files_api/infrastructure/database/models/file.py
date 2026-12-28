"""Modelo SQLAlchemy dos registros de arquivo.

Metadados e autorizacao dos arquivos vivem so no banco do Servico de Arquivos
(ADR-001 e secao 6.2 do HLD geral); o binario fica no armazenamento compativel com S3.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from files_api.domain.file import (
    FileAccessMode,
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
)
from files_api.infrastructure.database.base import Base


class FileModel(Base):
    """Tabela de registros de arquivo."""

    __tablename__ = "files"
    # Opcoes do filtro "Responsavel pelo envio" (`getFileUploaderOptions`, SPEC-001, R7):
    # agrupamento por quem enviou entre os arquivos liberados da biblioteca.
    __table_args__ = (
        Index("ix_files_uploaders", "status", "purpose", "uploaded_by_id", "uploaded_at"),
        # SPEC-002 (`data-model.md`, `files`): `own` so no arquivo com pasta.
        CheckConstraint("access_mode IN ('folder', 'own')", name="ck_files_access_mode"),
        CheckConstraint(
            "access_mode = 'folder' OR folder_id IS NOT NULL", name="ck_files_own_needs_folder"
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # 128: o tipo do DOCX tem 71 caracteres (SPEC-001, R4).
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    storage_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    uploaded_by_id: Mapped[str] = mapped_column(String(64), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    unlinked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    scan_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )
    # Pasta do arquivo da biblioteca e modo de acesso (SPEC-002). Os arquivos anteriores
    # ficam com `folder_id` nulo, em "Arquivos fora de pastas" (ADR-054, item 7).
    folder_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("folders.id"),
        nullable=True,
        index=True,
    )
    access_mode: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=FileAccessMode.FOLDER.value,
        server_default=FileAccessMode.FOLDER.value,
    )
    # Envio de varios arquivos, gerado pelo aplicativo (`uploadBatchId`, SPEC-040, D17):
    # agrupa os avisos de verificacao do mesmo envio. Ausente nos envios anteriores.
    upload_batch_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    @classmethod
    def create(cls, record: FileRecord) -> FileModel:
        model = cls(
            id=record.file_id,
            purpose=record.purpose.value,
            storage_key=record.storage_key,
            uploaded_by_id=record.uploaded_by_id,
            uploaded_at=record.uploaded_at,
            folder_id=record.folder_id,
            upload_batch_id=record.upload_batch_id,
        )
        model.update_from_domain(record)
        return model

    def update_from_domain(self, record: FileRecord) -> None:
        # Finalidade, chave, responsavel e envio sao imutaveis depois da criacao. Tipo e
        # tamanho mudam so no reprocessamento da quarentena (ADR-023).
        self.name = record.name
        self.content_type = record.content_type.value
        self.size_bytes = record.size_bytes
        self.status = record.status.value
        self.updated_at = record.updated_at
        self.unlinked_at = record.unlinked_at
        self.scan_requested_at = record.scan_requested_at
        # A pasta e fixada na criacao; o modo muda por `setFileAccessMode` (FR-014).
        self.access_mode = record.access_mode.value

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
            unlinked_at=_ensure_aware_utc(self.unlinked_at),
            name=self.name,
            upload_batch_id=self.upload_batch_id,
            scan_requested_at=(
                _ensure_aware_utc(self.scan_requested_at)
                if self.scan_requested_at is not None
                else None
            ),
            folder_id=self.folder_id,
            access_mode=FileAccessMode(self.access_mode or FileAccessMode.FOLDER.value),
        )


class FileLinkModel(Base):
    """Tabela de vinculos dos arquivos aos recursos dos servicos consumidores."""

    __tablename__ = "file_links"

    file_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("files.id", ondelete="CASCADE"),
        primary_key=True,
    )
    resource_type: Mapped[str] = mapped_column(String(64), primary_key=True)
    resource_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    linked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    @classmethod
    def create(cls, link: FileLink) -> FileLinkModel:
        return cls(
            file_id=link.file_id,
            resource_type=link.resource_type,
            resource_id=link.resource_id,
            linked_at=link.linked_at,
        )


def _ensure_aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
