"""Schemas HTTP do catalogo de cargos, em camelCase (ADR-010) e sem campos extras (ADR-011).

A entrada nao aceita `code` nem `status`: o codigo e gerado pelo sistema e a situacao
muda por rotas proprias.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from org_api.api.schemas.listing import PAGE_SIZE_MAX, SortOrder
from org_api.application.ports.job_title_repository import JobTitleSortBy
from org_api.domain.job_title import JobTitleData
from org_api.domain.status_filter import StatusFilter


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


class JobTitleParentInput(BaseModel):
    """Corpo de `updateJobTitleParent` (`JobTitleParentInput`); `null` coloca o cargo no topo.

    O campo e obrigatorio mesmo para o topo: o corpo vazio e recusado com HTTP 400.
    """

    model_config = ConfigDict(extra="forbid")

    parentJobTitleId: str | None = Field(min_length=1)


class SectorTypeFilter(str, Enum):
    """Valores de `sector.type` aceitos pelo filtro `sectorType` do contrato."""

    OPERATIONAL = "operational"
    ADMINISTRATIVE = "administrative"
    SUPPORT = "support"


class JobTitleListQuery(BaseModel):
    """Parametros da listagem de cargos; os desconhecidos sao recusados (ADR-011).

    `sectorType` filtra pelos setores ativos que listam o cargo (TASK-ORG-017), e
    `descendantOf`, pelos cargos abaixo do informado na arvore (TASK-ORG-057).
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    sortBy: JobTitleSortBy = JobTitleSortBy.NAME
    sortOrder: SortOrder = SortOrder.ASC
    status: StatusFilter | None = None
    search: str | None = None
    sectorType: SectorTypeFilter | None = None
    descendantOf: str | None = Field(default=None, min_length=1)
