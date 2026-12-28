"""Parametro `LookupIds` de `lookupPropertiesByIds` e `lookupJobTitlesByIds` (SPEC-022)."""

from __future__ import annotations

from typing import Annotated

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from org_api.application.structure_lookup_queries import LOOKUP_IDS_MAX

LOOKUP_ID_MAX_LENGTH = 64

LookupId = Annotated[str, Field(min_length=1, max_length=LOOKUP_ID_MAX_LENGTH)]


class LookupIdsQuery(BaseModel):
    """De 1 a 100 parametros `id`, cada um com ate 64 caracteres; outro parametro e
    recusado com 400 (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    id: list[LookupId] = Field(min_length=1, max_length=LOOKUP_IDS_MAX)


def parse_lookup_ids(request: Request) -> tuple[str, ...]:
    """Le os `id` repetidos da query string (`style: form`, `explode: true`)."""

    values: dict[str, list[str]] = {}
    for name, value in request.query_params.multi_items():
        values.setdefault(name, []).append(value)

    try:
        query = LookupIdsQuery.model_validate(values)
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc

    return tuple(query.id)
