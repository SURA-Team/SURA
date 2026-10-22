"""Schemas HTTP de arquivo, em camelCase (ADR-010) e sem campos extras (ADR-011)."""

from __future__ import annotations

from enum import Enum

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from files_api.application.file_search_service import FileSearchCriteria
from files_api.application.ports.file_repository import FileSortBy
from files_api.domain.file import MAX_SIZE_BYTES, FileContentType, FilePurpose, NewFile

PAGE_SIZE_MAX = 100
INT32_MAX = 2_147_483_647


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


class SortOrder(str, Enum):
    """Sentido da ordenacao (`sortOrder` do `searchFiles`)."""

    ASC = "asc"
    DESC = "desc"


class FileSearchQuery(BaseModel):
    """Parametros do `searchFiles`; os desconhecidos sao recusados (ADR-011).

    Paginacao e ordenacao seguem o contrato de Arquivos: `pageSize` padrao 20 e maximo
    100, e ordenacao padrao por `uploadedAt` decrescente. As datas exigem fuso (ISO 8601
    UTC), e `uploadedFrom` precisa ser anterior a `uploadedTo`.
    """

    model_config = ConfigDict(extra="forbid")

    # `page` e `int32` no contrato: acima disso, 400, e nao um OFFSET fora do `bigint`.
    page: int = Field(default=1, ge=1, le=INT32_MAX)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    # Sem limite de tamanho, como no contrato: um texto maior que o nome so nao encontra nada.
    search: str | None = Field(default=None, min_length=1)
    contentType: FileContentType | None = None
    uploadedById: str | None = Field(default=None, min_length=1)
    uploadedFrom: AwareDatetime | None = None
    uploadedTo: AwareDatetime | None = None
    sortBy: FileSortBy = FileSortBy.UPLOADED_AT
    sortOrder: SortOrder = SortOrder.DESC

    @model_validator(mode="after")
    def _periodo_em_ordem(self) -> FileSearchQuery:
        if (
            self.uploadedFrom is not None
            and self.uploadedTo is not None
            and self.uploadedFrom >= self.uploadedTo
        ):
            raise ValueError("uploadedFrom deve ser anterior a uploadedTo.")
        return self

    def to_criteria(self) -> FileSearchCriteria:
        return FileSearchCriteria(
            page=self.page,
            page_size=self.pageSize,
            search=self.search,
            content_type=self.contentType,
            uploaded_by_id=self.uploadedById,
            uploaded_from=self.uploadedFrom,
            uploaded_to=self.uploadedTo,
            sort_by=self.sortBy,
            descending=self.sortOrder is SortOrder.DESC,
        )
