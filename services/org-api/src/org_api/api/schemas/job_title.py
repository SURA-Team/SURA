"""Schemas HTTP do catalogo de cargos, em camelCase (ADR-010) e sem campos extras (ADR-011).

A entrada nao aceita `code` nem `status`: o codigo e gerado pelo sistema e a situacao
muda por rotas proprias.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from org_api.application.ports.job_title_repository import JobTitleSortBy
from org_api.domain.job_title import JobTitleData, JobTitleStatus

PAGE_SIZE_MAX = 100


class JobTitleInput(BaseModel):
    """Corpo do cadastro e da edicao de cargo (`JobTitleInput`)."""

    model_config = ConfigDict(extra="forbid")

    # O limite do nome acompanha a coluna da tabela job_titles, para que um valor longo
    # demais seja recusado com HTTP 400, e nao no banco.
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None

    @field_validator("name")
    @classmethod
    def _recusar_somente_espacos(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("O campo nao pode ficar vazio.")
        return stripped

    @field_validator("description")
    @classmethod
    def _normalizar_descricao(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    def to_domain(self) -> JobTitleData:
        return JobTitleData(name=self.name, description=self.description)


class SortOrder(str, Enum):
    """Sentido da ordenacao (`sortOrder`)."""

    ASC = "asc"
    DESC = "desc"


class SectorTypeFilter(str, Enum):
    """Valores de `sector.type` aceitos pelo filtro `sectorType` do contrato."""

    OPERATIONAL = "operational"
    ADMINISTRATIVE = "administrative"
    SUPPORT = "support"


class JobTitleListQuery(BaseModel):
    """Parametros da listagem de cargos; os desconhecidos sao recusados (ADR-011).

    PENDENTE: `sectorType` e aceito e validado, mas nao filtra. O cargo nao tem tipo de
    setor, e o contrato ainda nao define a base do filtro (pendencia de `createJobTitle`).
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    sortBy: JobTitleSortBy = JobTitleSortBy.NAME
    sortOrder: SortOrder = SortOrder.ASC
    status: JobTitleStatus | None = None
    search: str | None = None
    sectorType: SectorTypeFilter | None = None
