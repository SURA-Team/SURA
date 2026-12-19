"""Responsabilidades e propriedades, em Estrutura Organizacional (SPEC-002, R1 e R2).

Rotas internas com o token de servico para `estrutura-organizacional` (ADR-031), sem
cache e sem replica (ADR-054, item 8):

- `getUserManagedUnits` (`GET /managed-units/{userId}`): pessoa desconhecida volta com as
  duas listas vazias, e nao com erro;
- `getUnitManagers` (`GET /unit-managers`): os responsaveis da unidade, para o aviso do
  acesso de emergencia (SPEC-002, FR-018);
- `lookupPropertiesByIds` (`GET /properties/lookup`): o tipo e o nome da propriedade;
- `listPropertyDirectory` (`GET /properties/directory`, D1 do plano).

Falha vira `DirectoryUnavailableError` (ADR-007).
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, TypeVar
from urllib.parse import quote

import httpx

from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    DirectorySector,
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import DirectoryUnavailableError
from files_api.domain.folder import PropertyType
from files_api.infrastructure.clients.internal_http import InternalHttpCaller

LOOKUP_MAX_IDS = 100
T = TypeVar("T")


class OrgApiManagedUnitsClient:
    """Implementa a porta `OrganizationDirectory`."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def get_managed_units(self, user_id: str, correlation_id: str | None) -> ManagedUnits:
        response = self._caller.get(
            f"managed-units/{quote(user_id, safe='')}", correlation_id=correlation_id
        )
        return self._parse(response, correlation_id, _parse_managed_units)

    def get_unit_managers(
        self,
        property_id: str,
        sector_id: str | None,
        correlation_id: str | None,
    ) -> tuple[str, ...]:
        params = [("propertyId", property_id)]
        if sector_id is not None:
            params.append(("sectorId", sector_id))
        response = self._caller.get(
            "unit-managers", params=params, correlation_id=correlation_id
        )
        return self._parse(response, correlation_id, _parse_unit_managers)

    def lookup_properties(
        self,
        property_ids: Iterable[str],
        correlation_id: str | None,
    ) -> dict[str, PropertyInfo]:
        unique_ids = list(dict.fromkeys(property_ids))
        found: dict[str, PropertyInfo] = {}
        for start in range(0, len(unique_ids), LOOKUP_MAX_IDS):
            chunk = unique_ids[start : start + LOOKUP_MAX_IDS]
            response = self._caller.get(
                "properties/lookup",
                params=[("id", property_id) for property_id in chunk],
                correlation_id=correlation_id,
            )
            found.update(self._parse(response, correlation_id, _parse_properties))
        return found

    def list_property_directory(
        self,
        correlation_id: str | None,
    ) -> tuple[DirectoryProperty, ...]:
        response = self._caller.get("properties/directory", correlation_id=correlation_id)
        return self._parse(response, correlation_id, _parse_directory)

    def _parse(
        self,
        response: httpx.Response,
        correlation_id: str | None,
        parse: Callable[[Any], T],
    ) -> T:
        try:
            result = parse(response.json()["data"])
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DirectoryUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()
        return result


def _text(value: Any) -> str:
    if not isinstance(value, str):
        raise TypeError("Campo de texto em formato invalido.")
    return value


def _list(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise TypeError("Lista em formato invalido.")
    return value


def _parse_managed_units(data: Any) -> ManagedUnits:
    return ManagedUnits(
        properties=frozenset(_text(item["propertyId"]) for item in _list(data["properties"])),
        property_sectors=frozenset(
            (_text(item["propertyId"]), _text(item["sectorId"]))
            for item in _list(data["propertySectors"])
        ),
    )


def _parse_unit_managers(data: Any) -> tuple[str, ...]:
    return tuple(_text(user_id) for user_id in _list(data["userIds"]))


def _parse_properties(data: Any) -> dict[str, PropertyInfo]:
    found = {}
    for item in _list(data["items"]):
        property_id = _text(item["id"])
        found[property_id] = PropertyInfo(
            property_id=property_id,
            name=_text(item["name"]),
            property_type=PropertyType(item["type"]),
        )
    return found


def _parse_directory(data: Any) -> tuple[DirectoryProperty, ...]:
    entries = []
    for item in _list(data["items"]):
        sectors = tuple(
            DirectorySector(sector_id=_text(sector["id"]), name=_text(sector["name"]))
            for sector in _list(item["sectors"])
        )
        entries.append(
            DirectoryProperty(
                property_id=_text(item["id"]),
                name=_text(item["name"]),
                property_type=PropertyType(item["type"]),
                sectors=sectors,
            )
        )
    return tuple(entries)
