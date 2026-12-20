"""Contagem de colaboradores pelo cliente HTTP real do Servico de Usuarios.

O Servico de Usuarios e simulado por um transporte HTTP que segue o contrato de
`countPropertyUserLinks`. Pelo ADR-021, o resultado nao demonstra sozinho a integracao
com o servico real.
"""

from __future__ import annotations

from collections.abc import Iterator

import httpx
import pytest
from property_contract_support import ADMIN_TOKEN, ContractContext, contract_context

from org_api.api.dependencies import get_collaborator_counter, get_users_api_client
from org_api.infrastructure.clients import CircuitBreaker, UsersApiLinkCountClient
from org_api.main import app


class UsersApiStub:
    """Servico de Usuarios simulado no transporte HTTP."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.pending: dict[str, int] = {}
        self.down = False
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)

        items = [
            {
                "propertyId": pid,
                "collaboratorsCount": self.counts.get(pid, 0),
                "pendingInvitationsCount": self.pending.get(pid, 0),
            }
            for pid in request.url.params.get_list("propertyId")
        ]
        return httpx.Response(200, json={"success": True, "data": {"items": items}})


@pytest.fixture
def users() -> UsersApiStub:
    return UsersApiStub()


@pytest.fixture
def api(users: UsersApiStub) -> Iterator[ContractContext]:
    client = UsersApiLinkCountClient(
        client=httpx.Client(base_url="http://users-api/api/v1", transport=httpx.MockTransport(users)),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
    )
    for context in contract_context():
        app.dependency_overrides.pop(get_collaborator_counter)
        app.dependency_overrides[get_users_api_client] = lambda: client
        yield context


def test_ListagemTrazAContagemDoServicoDeUsuariosEmUmaConsulta(
    api: ContractContext,
    users: UsersApiStub,
) -> None:
    first = api.create(name="Hotel A", document="11111111000191")
    second = api.create(name="Hotel B", document="22222222000191")
    users.counts[first["id"]] = 42
    users.requests.clear()

    response = api.client.get(
        "/api/v1/properties",
        headers={**api.headers(), "X-Correlation-ID": "corr-lista"},
    )

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [(item["id"], item["collaboratorsCount"]) for item in items] == [
        (first["id"], 42),
        (second["id"], 0),
    ]
    [request] = users.requests
    assert request.url.path == "/api/v1/users/link-counts"
    assert request.url.params.get_list("propertyId") == [first["id"], second["id"]]
    assert request.headers["Authorization"] == f"Bearer {ADMIN_TOKEN}"
    assert request.headers["X-Correlation-ID"] == "corr-lista"


def test_InativacaoComColaboradoresInformadosPeloServicoRetorna409(
    api: ContractContext,
    users: UsersApiStub,
) -> None:
    created = api.create()
    users.counts[created["id"]] = 120
    users.pending[created["id"]] = 3

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "PROPERTY_HAS_LINKED_USERS"
    assert response.json()["error"]["details"] == {
        "linkedUsersCount": 120,
        "effects": {"pendingInvitationsCount": 3},
    }


def test_InativacaoSemColaboradoresNoServicoInativa(api: ContractContext) -> None:
    created = api.create()

    response = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert response.status_code == 200
    assert response.json()["data"]["status"] == "inactive"


def test_ServicoDeUsuariosForaDoArDegradaALeituraEImpedeAInativacao(
    api: ContractContext,
    users: UsersApiStub,
) -> None:
    created = api.create()
    users.down = True

    listing = api.client.get("/api/v1/properties", headers=api.headers())
    detail = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())
    inactivation = api.client.post(
        f"/api/v1/properties/{created['id']}/inactivate",
        headers=api.headers(),
    )

    assert listing.status_code == 200
    assert listing.json()["data"]["items"][0]["collaboratorsCount"] is None
    assert detail.status_code == 200
    assert detail.json()["data"]["collaboratorsCount"] is None
    assert inactivation.status_code == 503
    assert inactivation.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
