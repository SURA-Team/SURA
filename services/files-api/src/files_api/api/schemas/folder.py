"""Schemas das operacoes de pasta (contrato de Arquivos, tag `Pastas`; SPEC-002).

Campos desconhecidos sao recusados com HTTP 400 (ADR-011). As regras que dependem do
estado (nome repetido, tipo da concessao, motivo) ficam nos casos de uso.
"""

from __future__ import annotations

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from files_api.api.schemas.file import INT32_MAX, PAGE_SIZE_MAX
from files_api.application.access_grant_service import GrantInput
from files_api.domain.access import GrantType
from files_api.domain.file import FileAccessMode


class FolderListQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1, le=INT32_MAX)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    parentId: str | None = Field(default=None, min_length=1, max_length=64)
    search: str | None = Field(default=None, min_length=1)


class CreateFolderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # O servico tira os espacos das pontas e recusa o controle (`details.field: name`).
    name: str = Field(min_length=1, max_length=255)
    parentId: str | None = Field(default=None, min_length=1, max_length=64)


class RenameFolderInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)


class CreateAccessGrantInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: GrantType
    roleCode: str | None = Field(default=None, min_length=1, max_length=64)
    propertyId: str | None = Field(default=None, min_length=1, max_length=64)
    sectorId: str | None = Field(default=None, min_length=1, max_length=64)
    userId: str | None = Field(default=None, min_length=1, max_length=64)
    reason: str | None = Field(default=None, min_length=1, max_length=500)
    expiresAt: AwareDatetime | None = None

    def to_input(self) -> GrantInput:
        return GrantInput(
            grant_type=self.type,
            role_code=self.roleCode,
            property_id=self.propertyId,
            sector_id=self.sectorId,
            user_id=self.userId,
            reason=self.reason,
            expires_at=self.expiresAt,
        )


class CreateEmergencyAccessInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=500)


class FileAccessModeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: FileAccessMode
