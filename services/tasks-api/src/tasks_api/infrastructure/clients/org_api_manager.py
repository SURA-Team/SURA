"""Gestor organizacional em Estrutura Organizacional (`resolveOrganizationalManager`).

`GET /organizational-managers/resolve` e operacao interna sem credencial de usuario, com o
tasks-api como consumidor e o token de servico para `estrutura-organizacional` (ADR-031),
que `InternalHttpCaller` envia (SPEC-035, T076, D11). A propriedade inativa ou
inexistente volta com os dois campos nulos, com 200. No modelo de T056.
"""

from __future__ import annotations

from typing import Any

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.organizational_manager import ManagerResolution
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller

RESOLVE_MANAGER_PATH = "organizational-managers/resolve"
SOURCES = frozenset({"sector", "property"})


class OrgApiManagerClient:
    """Implementa a porta `OrganizationalManagers` sobre Estrutura Organizacional."""

    def __init__(self, caller: InternalHttpCaller) -> None:
        self._caller = caller

    def resolve(
        self,
        property_id: str,
        sector_id: str | None,
        user_id: str | None,
        correlation_id: str | None,
    ) -> ManagerResolution:
        params = {"propertyId": property_id}
        if sector_id is not None:
            params["sectorId"] = sector_id
        if user_id is not None:
            params["userId"] = user_id
        response = self._caller.get(
            RESOLVE_MANAGER_PATH, params=params, correlation_id=correlation_id
        )
        try:
            resolution = _parse(response.json()["data"])
        except (ValueError, KeyError, TypeError) as exc:
            self._caller.record_invalid_response(correlation_id, exc)
            raise DependencyUnavailableError(self._caller.dependency) from exc
        self._caller.record_success()

        return resolution


def _parse(data: Any) -> ManagerResolution:
    if not isinstance(data, dict):
        raise TypeError("Resposta em formato invalido.")
    manager_id, source = data["managerId"], data["source"]
    if manager_id is None and source is None:
        return ManagerResolution(None, None)
    if not isinstance(manager_id, str) or not manager_id or source not in SOURCES:
        raise TypeError("Gestor em formato invalido.")
    return ManagerResolution(manager_id=manager_id, source=source)
