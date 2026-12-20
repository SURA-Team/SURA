"""Parametros e respostas de `resolveOrganizationalManager` (SPEC-035, D11) e de
`getOrganizationalManagerUnits` (SPEC-038, D2)."""

from __future__ import annotations

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from org_api.application.organizational_manager_queries import (
    ManagedPeople,
    OrganizationalManager,
)

IDENTIFIER_MAX_LENGTH = 64


class OrganizationalManagerQuery(BaseModel):
    """`propertyId` obrigatorio, `sectorId` e `userId` opcionais, de 1 a 64 caracteres; outro
    parametro e recusado com 400 (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    propertyId: str = Field(min_length=1, max_length=IDENTIFIER_MAX_LENGTH)
    sectorId: str | None = Field(
        default=None, min_length=1, max_length=IDENTIFIER_MAX_LENGTH
    )
    userId: str | None = Field(default=None, min_length=1, max_length=IDENTIFIER_MAX_LENGTH)


class ManagedUnitsQuery(BaseModel):
    """`userId` obrigatorio, de 1 a 64 caracteres; outro parametro e recusado (ADR-011)."""

    model_config = ConfigDict(extra="forbid")

    userId: str = Field(min_length=1, max_length=IDENTIFIER_MAX_LENGTH)


def parse_organizational_manager_query(request: Request) -> OrganizationalManagerQuery:
    return _parse(OrganizationalManagerQuery, request)


def parse_managed_units_query(request: Request) -> ManagedUnitsQuery:
    return _parse(ManagedUnitsQuery, request)


def _parse[QueryT: BaseModel](model: type[QueryT], request: Request) -> QueryT:
    try:
        return model.model_validate(dict(request.query_params))
    except ValidationError as exc:
        raise RequestValidationError(
            [{**error, "loc": ("query", *error["loc"])} for error in exc.errors()]
        ) from exc


def present_organizational_manager(manager: OrganizationalManager) -> dict[str, str | None]:
    """`OrganizationalManagerResolution` do contrato."""

    return {"managerId": manager.manager_id, "source": manager.source}


def present_managed_units(people: ManagedPeople) -> dict[str, list[dict[str, str]]]:
    """`ManagedUnitsResult` do contrato."""

    return {
        "units": [
            {
                "propertyId": unit.property_id,
                "propertyName": unit.property_name,
                "sectorId": unit.sector_id,
                "sectorName": unit.sector_name,
                "source": unit.source,
            }
            for unit in people.units
        ],
        "sectorManagers": [
            {
                "propertyId": manager.property_id,
                "propertyName": manager.property_name,
                "sectorId": manager.sector_id,
                "sectorName": manager.sector_name,
                "userId": manager.user_id,
            }
            for manager in people.sector_managers
        ],
    }
