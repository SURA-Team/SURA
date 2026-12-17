"""Parametros e resposta de `resolveOrganizationalManager` (SPEC-035, D11)."""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from org_api.application.organizational_manager_queries import OrganizationalManager

IDENTIFIER_MAX_LENGTH = 64


class OrganizationalManagerQuery(BaseModel):
    """`propertyId` obrigatorio e `sectorId` opcional, de 1 a 64 caracteres; outro
    parametro e recusado com 400 (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    propertyId: str = Field(min_length=1, max_length=IDENTIFIER_MAX_LENGTH)
    sectorId: str | None = Field(
        default=None, min_length=1, max_length=IDENTIFIER_MAX_LENGTH
    )


def parse_organizational_manager_query(request: Request) -> OrganizationalManagerQuery:
    try:
        return OrganizationalManagerQuery.model_validate(dict(request.query_params))
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc


def present_organizational_manager(manager: OrganizationalManager) -> dict[str, str | None]:
    """`OrganizationalManagerResolution` do contrato."""

    return {"managerId": manager.manager_id, "source": manager.source}
