"""Cliente do gestor organizacional com `httpx.MockTransport` (SPEC-035, T076)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from tasks_api.application.errors import DependencyUnavailableError
from tasks_api.application.ports.organizational_manager import ManagerResolution
from tasks_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from tasks_api.infrastructure.clients.internal_http import InternalHttpCaller
from tasks_api.infrastructure.clients.org_api_manager import OrgApiManagerClient

Handler = Callable[[httpx.Request], httpx.Response]


def _client(handler: Handler) -> OrgApiManagerClient:
    return OrgApiManagerClient(
        InternalHttpCaller(
            dependency="org-api",
            client=httpx.Client(
                base_url="http://org-api.local/api/v1/", transport=httpx.MockTransport(handler)
            ),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            max_retries=0,
        )
    )


def _ok(data: object) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": data})


def test_envia_propriedade_setor_e_pessoa_e_le_o_gestor() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"managerId": "user-10", "source": "property"})

    resolution = _client(handler).resolve("p-1", "s-1", "user-20", "c-1")

    assert resolution == ManagerResolution("user-10", "property")
    assert seen[0].url.path == "/api/v1/organizational-managers/resolve"
    assert dict(seen[0].url.params) == {
        "propertyId": "p-1",
        "sectorId": "s-1",
        "userId": "user-20",
    }
    assert seen[0].headers["X-Correlation-ID"] == "c-1"


def test_sem_setor_e_sem_pessoa_nao_envia_os_parametros() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok({"managerId": "user-11", "source": "sector"})

    assert _client(handler).resolve("p-1", None, None, None) == ManagerResolution("user-11", "sector")
    assert dict(seen[0].url.params) == {"propertyId": "p-1"}


def test_sem_gestor_volta_os_dois_nulos() -> None:
    client = _client(lambda request: _ok({"managerId": None, "source": None}))

    assert client.resolve("p-2", None, None, None) == ManagerResolution(None, None)


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(500),
        httpx.Response(403, json={"success": False}),
        _ok({"managerId": "user-10"}),
        _ok({"managerId": "user-10", "source": "outra"}),
        _ok({"managerId": None, "source": "property"}),
        _ok({"managerId": "", "source": "property"}),
        _ok(["user-10"]),
    ],
    ids=["500", "403", "sem-source", "source-desconhecida", "gestor-nulo-com-fonte", "gestor-vazio", "lista"],
)
def test_falha_ou_resposta_inesperada_vira_indisponibilidade(response: httpx.Response) -> None:
    with pytest.raises(DependencyUnavailableError):
        _client(lambda request: response).resolve("p-1", None, None, None)
