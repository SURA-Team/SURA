"""Unidades do gestor em Estrutura Organizacional (`getUserManagedUnits`; SPEC-038, T007).

`GET /organizational-managers/managed-units` e operacao interna sem credencial de usuario,
com o tasks-api como consumidor e o token de servico para `estrutura-organizacional`
(ADR-031), que `InternalHttpCaller` envia. No modelo de `org_api_manager.py`.
"""

from __future__ import annotations

from typing import Any

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.managed_units import ManagedUnitRef
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller

MANAGED_UNITS_PATH = "organizational-managers/managed-units"
SOURCES = frozenset({"sector", "property"})


class OrgApiManagedUnitsClient:
    """Implementa a porta `ManagedUnits` sobre Estrutura Organizacional."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def units_of(self, user_id: str, correlation_id: str | None) -> tuple[ManagedUnitRef, ...]:
        response = self._caller.get(
            MANAGED_UNITS_PATH, params={"userId": user_id}, correlation_id=correlation_id
        )
        try:
            units = response.json()["data"]["units"]
            if not isinstance(units, list):
                raise TypeError("units deve ser uma lista.")
            result = tuple(_parse(unit) for unit in units)
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()

        return result


def _parse(unit: Any) -> ManagedUnitRef:
    if not isinstance(unit, dict) or unit.get("source") not in SOURCES:
        raise TypeError("Unidade em formato invalido.")
    values = [unit[name] for name in ("propertyId", "propertyName", "sectorId", "sectorName")]
    if not all(isinstance(value, str) and value for value in values):
        raise TypeError("Unidade em formato invalido.")
    property_id, property_name, sector_id, sector_name = values
    return ManagedUnitRef(property_id, property_name, sector_id, sector_name, unit["source"])
