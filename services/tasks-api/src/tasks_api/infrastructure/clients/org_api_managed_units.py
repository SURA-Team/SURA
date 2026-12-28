"""Unidades do gestor em Estrutura Organizacional (`getOrganizationalManagerUnits`; SPEC-038, T007).

`GET /organizational-managers/managed-units` e operacao interna sem credencial de usuario,
com o tasks-api como consumidor e o token de servico para `estrutura-organizacional`
(ADR-031), que `InternalHttpCaller` envia. No modelo de `org_api_manager.py`.
"""

from __future__ import annotations

import unicodedata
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
            data = response.json()["data"]
            units, sector_managers = data["units"], data["sectorManagers"]
            if not isinstance(units, list) or not isinstance(sector_managers, list):
                raise TypeError("units e sectorManagers devem ser listas.")
            result = [_parse(unit) for unit in units]
            result.extend(_parse_sector_manager(manager) for manager in sector_managers)
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()

        # As duas listas viram uma so, na ordem dos nomes, para o filtro do painel.
        return tuple(
            sorted(
                result,
                key=lambda unit: (
                    _fold(unit.property_name), _fold(unit.sector_name), unit.property_id, unit.sector_id
                ),
            )
        )


PAIR_FIELDS = ("propertyId", "propertyName", "sectorId", "sectorName")


def _parse(unit: Any) -> ManagedUnitRef:
    if not isinstance(unit, dict) or unit.get("source") not in SOURCES:
        raise TypeError("Unidade em formato invalido.")
    return ManagedUnitRef(*_texts(unit, PAIR_FIELDS), source=unit["source"])


def _parse_sector_manager(manager: Any) -> ManagedUnitRef:
    """O principal do setor responde ao da propriedade (DEC-093): a unidade so com ele."""

    if not isinstance(manager, dict):
        raise TypeError("Principal de setor em formato invalido.")
    *pair, user_id = _texts(manager, (*PAIR_FIELDS, "userId"))
    return ManagedUnitRef(*pair, source="property", only_user_id=user_id)


def _texts(item: dict[str, Any], names: tuple[str, ...]) -> list[str]:
    values = [item[name] for name in names]
    if not all(isinstance(value, str) and value for value in values):
        raise TypeError("Unidade em formato invalido.")
    return values


def _fold(name: str) -> str:
    decomposed = unicodedata.normalize("NFKD", name)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()
