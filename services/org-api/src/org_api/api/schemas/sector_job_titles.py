"""Schema HTTP da lista de cargos do setor, em camelCase (ADR-010) e estrito (ADR-011)."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# O limite acompanha a coluna job_title_id, para que um valor longo demais seja recusado
# com HTTP 400, e nao no banco.
JobTitleIdValue = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class SectorJobTitlesInput(BaseModel):
    """Corpo de `replaceSectorJobTitles`: a lista completa pretendida, que pode ser vazia."""

    model_config = ConfigDict(extra="forbid")

    jobTitleIds: list[JobTitleIdValue] = Field(max_length=500)
