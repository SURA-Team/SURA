"""Cliente das unidades do gestor com `httpx.MockTransport` (SPEC-038, T007; DEC-093)."""

from __future__ import annotations

from typing import Any

import httpx
import pytest

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.managed_units import ManagedUnitRef
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.clients.org_api_managed_units import (
    OrgApiManagedUnitsClient,
)

PAIR = {"propertyId": "p-1", "propertyName": "Hotel Batel", "sectorId": "s-2", "sectorName": "Recepção"}
UNIT = {**PAIR, "source": "property"}
SECTOR_MANAGER = {**PAIR, "sectorId": "s-1", "sectorName": "Áreas comuns", "userId": "caio"}


def _units_of(response: httpx.Response) -> tuple[ManagedUnitRef, ...]:
    client = OrgApiManagedUnitsClient(
        InternalHttpCaller(
            dependency="org-api",
            client=httpx.Client(
                base_url="http://org-api.local/api/v1/",
                transport=httpx.MockTransport(lambda request: response),
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=0,
        )
    )
    return client.units_of("gestor", "c-1")


def _ok(data: Any) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def test_junta_as_unidades_e_os_principais_de_setor_pela_ordem_dos_nomes() -> None:
    units = _units_of(_ok({"units": [UNIT], "sectorManagers": [SECTOR_MANAGER]}))

    assert units == (
        ManagedUnitRef("p-1", "Hotel Batel", "s-1", "Áreas comuns", "property", "caio"),
        ManagedUnitRef("p-1", "Hotel Batel", "s-2", "Recepção", "property"),
    )


def test_quem_nao_e_gestor_volta_vazio() -> None:
    assert _units_of(_ok({"units": [], "sectorManagers": []})) == ()


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        _ok({"units": [UNIT]}),
        _ok({"units": [{**UNIT, "source": "outra"}], "sectorManagers": []}),
        _ok({"units": [], "sectorManagers": [PAIR]}),
        _ok({"units": [], "sectorManagers": [{**SECTOR_MANAGER, "userId": ""}]}),
        _ok({"units": [], "sectorManagers": ["caio"]}),
    ],
    ids=["500", "sem-principais", "fonte-desconhecida", "sem-pessoa", "pessoa-vazia", "texto"],
)
def test_falha_ou_resposta_inesperada_vira_indisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(DependencyUnavailableError):
        _units_of(response)
