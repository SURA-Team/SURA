"""Schemas HTTP dos setores de um tipo de propriedade, em camelCase (ADR-010) e estritos (ADR-011).

A entrada aceita so `sectorIds`: `presence` e qualquer outro campo sao recusados com HTTP 400.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# O limite acompanha a coluna sector_id, para que um valor longo demais seja recusado com
# HTTP 400, e nao no banco.
SectorIdValue = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class PropertyTypeSectorsInput(BaseModel):
    """Corpo de `replacePropertyTypeSectors`: a lista completa pretendida, que pode ser vazia."""

    model_config = ConfigDict(extra="forbid")

    sectorIds: list[SectorIdValue] = Field(max_length=500)
