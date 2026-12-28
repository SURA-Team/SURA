"""Schemas HTTP de setor, conforme o contrato de Estrutura Organizacional.

Os campos seguem o camelCase do ADR-010, e campos desconhecidos sao recusados com
HTTP 400 (ADR-011). Os limites de tamanho acompanham as colunas da tabela sectors.

O corpo de `createSector` tem so `name` e `type`: o cadastro nao aceita cargos, e
`jobTitleIds` e recusado como qualquer campo desconhecido (TASK-ORG-021). A lista de
cargos do setor e mantida por `PUT /sectors/{id}/job-titles`.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, field_validator

from org_api.api.schemas.listing import PAGE_SIZE_MAX, SortOrder
from org_api.application.ports.listing import ListSortBy
from org_api.application.sector_service import PresenceRankingMetric
from org_api.domain.brazilian_states import PropertyRegion
from org_api.domain.sector import SectorPresence, SectorType
from org_api.domain.sector_name import normalize_sector_name
from org_api.domain.status_filter import StatusFilter

SECTOR_NAME_MAX_LENGTH = 255


def _normalize_name(value: str) -> str:
    normalized = " ".join(value.split())
    if not normalized:
        raise ValueError("O nome do setor nao pode ficar vazio.")
    # A forma de comparacao pode crescer (por exemplo, "ß" vira "ss") e tambem precisa
    # caber na coluna normalized_name.
    if len(normalize_sector_name(normalized)) > SECTOR_NAME_MAX_LENGTH:
        raise ValueError("O nome do setor e longo demais.")
    return normalized


class SectorInput(BaseModel):
    """Corpo do cadastro de setor (`createSector`)."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=SECTOR_NAME_MAX_LENGTH)
    type: SectorType

    @field_validator("name")
    @classmethod
    def _normalizar_espacos(cls, value: str) -> str:
        return _normalize_name(value)


class SectorUpdateInput(BaseModel):
    """Corpo da edicao de setor (`SectorUpdateInput`).

    `presence`, `status` e `jobTitleIds` nao sao aceitos: a presenca e derivada, a
    inativacao tem rota propria e os cargos sao mantidos por `PUT
    /sectors/{id}/job-titles`. O tipo editavel segue o desenho provisorio do contrato.
    """

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=SECTOR_NAME_MAX_LENGTH)
    type: SectorType

    @field_validator("name")
    @classmethod
    def _normalizar_espacos(cls, value: str) -> str:
        return _normalize_name(value)


class SectorPropertyManagementQuery(BaseModel):
    """Parametros de `listSectorPropertyManagement` (SPEC-011); os desconhecidos sao
    recusados (ADR-011). Sem `status`, todas as unidades (DEC-012)."""

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    search: str | None = Field(default=None, max_length=255)
    status: StatusFilter = StatusFilter.ALL
    region: PropertyRegion | None = None


class SectorListQuery(BaseModel):
    """Parametros da listagem de setores; os desconhecidos sao recusados (ADR-011).

    Sem `status`, os setores inativos nao sao devolvidos (`RN-ORG-170`); `all` devolve ativos
    e inativos (DEC-012; SPEC-006, D1). `search` procura o
    nome sem diferenciar caixa e acento, e `presence` seleciona os setores vinculados ao tipo
    de propriedade correspondente. `pageSize` tem padrao 20 e maximo 100, como o
    parametro `PageSize` do contrato.
    """

    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1)
    pageSize: int = Field(default=20, ge=1, le=PAGE_SIZE_MAX)
    sortBy: ListSortBy = ListSortBy.NAME
    sortOrder: SortOrder = SortOrder.ASC
    status: StatusFilter | None = None
    search: str | None = Field(default=None, max_length=SECTOR_NAME_MAX_LENGTH)
    presence: SectorPresence | None = None
    type: SectorType | None = None


class SectorFormOptionsQuery(BaseModel):
    """`getSectorFormOptions` nao tem parametros; qualquer um e recusado (ADR-011)."""

    model_config = ConfigDict(extra="forbid")


class SectorReportQuery(BaseModel):
    """Filtros do relatorio de setores; os mesmos da listagem, sem paginacao e sem ordenacao."""

    model_config = ConfigDict(extra="forbid")

    status: StatusFilter | None = None
    search: str | None = Field(default=None, max_length=SECTOR_NAME_MAX_LENGTH)
    presence: SectorPresence | None = None
    type: SectorType | None = None


INT32_MAX = 2_147_483_647


class SectorPresenceRankingQuery(BaseModel):
    """Parametros de `getSectorPresenceRanking`; os desconhecidos sao recusados (ADR-011).

    Sem `metric`, o ranking usa `properties`. `limit` e um inteiro a partir de 1, no
    formato `int32` do contrato; sem ele, a lista traz todos os setores ativos.
    """

    model_config = ConfigDict(extra="forbid")

    metric: PresenceRankingMetric = PresenceRankingMetric.PROPERTIES
    limit: int | None = Field(default=None, ge=1, le=INT32_MAX)
