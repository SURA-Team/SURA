"""Schemas HTTP de arquivo, em camelCase (ADR-010) e sem campos extras (ADR-011)."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from files_api.domain.file import MAX_SIZE_BYTES, FileContentType, FilePurpose, NewFile


class CreateFileInput(BaseModel):
    """Corpo do `createFile`: tipo e tamanho validados na criacao do registro (ADR-015).

    O responsavel e a data de envio vem do servidor e nao sao aceitos no corpo.
    """

    model_config = ConfigDict(extra="forbid")

    # O contrato nao limita o nome; 255 acompanha a coluna, para que um nome longo
    # demais seja recusado com HTTP 400, e nao no banco.
    name: str | None = Field(default=None, min_length=1, max_length=255)
    contentType: FileContentType
    purpose: FilePurpose = FilePurpose.GENERAL
    # Estrito: texto, booleano ou decimal no lugar do inteiro sao recusados (ADR-011).
    sizeBytes: int = Field(strict=True, ge=1, le=MAX_SIZE_BYTES)

    @field_validator("name")
    @classmethod
    def _recusar_somente_espacos(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("O campo nao pode ficar vazio.")
        return stripped

    def to_domain(self) -> NewFile:
        return NewFile(
            content_type=self.contentType,
            size_bytes=self.sizeBytes,
            purpose=self.purpose,
            name=self.name,
        )
