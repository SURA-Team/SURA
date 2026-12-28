"""Parametros das consultas previas de impacto (SPEC-010, FR-017 e D6)."""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from org_api.api.schemas.property_type_sectors import SectorIdValue
from org_api.api.schemas.sector_job_titles import JobTitleIdValue

REMOVED_ITEMS_MAX = 100


class InactivationImpactQuery(BaseModel):
    """As consultas previas de inativacao nao tem parametros; qualquer um e recusado com 400
    (ADR-011)."""

    model_config = ConfigDict(extra="forbid")


class SectorsRemovalImpactQuery(BaseModel):
    """De 1 a 100 parametros `sectorId`; outro parametro e recusado com 400 (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    sectorId: list[SectorIdValue] = Field(min_length=1, max_length=REMOVED_ITEMS_MAX)


class JobTitlesRemovalImpactQuery(BaseModel):
    """De 1 a 100 parametros `jobTitleId`; outro parametro e recusado com 400 (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    jobTitleId: list[JobTitleIdValue] = Field(min_length=1, max_length=REMOVED_ITEMS_MAX)


def parse_repeated_query[ModelT: BaseModel](model: type[ModelT], request: Request) -> ModelT:
    """Le a query string, com os parametros repetidos em lista (`style: form`, `explode: true`)."""

    values: dict[str, list[str]] = {}
    for name, value in request.query_params.multi_items():
        values.setdefault(name, []).append(value)

    try:
        return model.model_validate(values)
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc
