"""Contrato de getPropertyFormOptions e listPropertyManagers e criterios de aceite da
TASK-ORG-020.

O Servico de Usuarios e simulado por um transporte HTTP que segue o contrato de
`listPropertyManagerCandidates`, com o cliente HTTP real. Pelo ADR-021, o resultado nao
demonstra sozinho a integracao com o servico real.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import httpx
import pytest
from property_contract_support import (
    ADMIN_TOKEN,
    INVALID_TOKEN,
    READER_TOKEN,
    UNAVAILABLE_TOKEN,
    WITHOUT_PROPERTY_READ_TOKEN,
    ContractContext,
    contract_context,
)

from org_api.api.dependencies import get_property_manager_client
from org_api.infrastructure.clients import CircuitBreaker, UsersApiPropertyManagerClient
from org_api.main import app

FORM_OPTIONS_PATH = "/api/v1/properties/form-options"
MANAGERS_PATH = "/api/v1/properties/managers"

ANA = {
    "id": "user-10",
    "name": "Ana Prado",
    "phone": "41999990001",
    "email": "ana.prado@exemplo.com",
}
ANDRE = {"id": "user-12", "name": "André Souza", "email": "andre@exemplo.com"}
JULIANA = {"id": "user-11", "name": "Juliana Andrade"}

UFS = {
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
}


class UsersApiStub:
    """Servico de Usuarios simulado no transporte HTTP (`listPropertyManagerCandidates`)."""

    def __init__(self) -> None:
        self.items: list[dict[str, Any]] = [ANA, ANDRE, JULIANA]
        self.down = False
        self.slow = False
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.down:
            raise httpx.ConnectError("Servico de Usuarios fora do ar", request=request)
        if self.slow:
            raise httpx.ReadTimeout("Servico de Usuarios sem resposta", request=request)

        limit = int(request.url.params["limit"])
        return httpx.Response(
            200, json={"success": True, "data": {"items": self.items[:limit]}}
        )


@pytest.fixture
def users() -> UsersApiStub:
    return UsersApiStub()


@pytest.fixture
def api(users: UsersApiStub) -> Iterator[ContractContext]:
    client = UsersApiPropertyManagerClient(
        client=httpx.Client(
            base_url="http://users-api/api/v1", transport=httpx.MockTransport(users)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
    )
    for context in contract_context():
        app.dependency_overrides[get_property_manager_client] = lambda: client
        yield context


# getPropertyFormOptions


def test_FormOptionsDevolveTiposUfsERegioesNoFormatoDoContrato(api: ContractContext) -> None:
    response = api.client.get(FORM_OPTIONS_PATH, headers=api.headers(READER_TOKEN))

    assert response.status_code == 200
    body = response.json()
    assert body.keys() == {"success", "data"}
    assert body["success"] is True
    # Sem `statuses`: a situacao nao e escolhida no formulario (ADR-037, item 4; SPEC-005).
    assert body["data"].keys() == {"types", "states", "regions"}
    for options in body["data"].values():
        assert all(option.keys() == {"label", "value"} for option in options)
    assert body["data"]["types"] == [
        {"label": "Hotel", "value": "hotel"},
        {"label": "Sede", "value": "headquarters"},
    ]
    states = body["data"]["states"]
    assert len(states) == 27
    assert {state["value"] for state in states} == UFS
    assert {"label": "PR — Paraná", "value": "PR"} in states
    # As cinco regioes, sempre todas e na ordem do filtro (decisao DOC-060).
    assert body["data"]["regions"] == [
        {"label": "Norte", "value": "north"},
        {"label": "Nordeste", "value": "northeast"},
        {"label": "Centro-Oeste", "value": "center_west"},
        {"label": "Sudeste", "value": "southeast"},
        {"label": "Sul", "value": "south"},
    ]


# Enum `PropertyRegion` de docs/04-contratos/openapi/estrutura-organizacional.openapi.yaml,
# na ordem do filtro (DOC-060, q4 a q6).
CONTRACT_PROPERTY_REGIONS = ["north", "northeast", "center_west", "southeast", "south"]


def test_RegioesDasOpcoesSaoAsDoSchemaPropertyRegionNaOrdemDoFiltro(api: ContractContext) -> None:
    """SPEC-005, historia 5, cenario 1: as opcoes do filtro vem do servidor (D3 e D8)."""

    response = api.client.get(FORM_OPTIONS_PATH, headers=api.headers(READER_TOKEN))

    regions = response.json()["data"]["regions"]
    assert [option["value"] for option in regions] == CONTRACT_PROPERTY_REGIONS
    assert all(option["label"].strip() for option in regions)


def test_FormOptionsNaoConsultaOServicoDeUsuarios(
    api: ContractContext, users: UsersApiStub
) -> None:
    api.client.get(FORM_OPTIONS_PATH, headers=api.headers())

    assert users.requests == []


# listPropertyManagers


def test_ManagersSemParametrosRepassaLimit8EDevolveOsItens(
    api: ContractContext, users: UsersApiStub
) -> None:
    response = api.client.get(
        MANAGERS_PATH, headers={**api.headers(READER_TOKEN), "X-Correlation-ID": "corr-resp"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body.keys() == {"success", "data"}
    assert body["success"] is True
    assert body["data"] == {"items": [ANA, ANDRE, JULIANA]}
    [request] = users.requests
    assert request.url.path == "/api/v1/users/property-manager-candidates"
    assert request.url.params.multi_items() == [("limit", "8")]
    assert request.headers["X-Correlation-ID"] == "corr-resp"


def test_ManagersRepassaQueryELimitEDevolveNaMesmaOrdem(
    api: ContractContext, users: UsersApiStub
) -> None:
    users.items = [JULIANA, ANA, ANDRE]

    response = api.client.get(
        MANAGERS_PATH, params={"query": "ana", "limit": 3}, headers=api.headers()
    )

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["data"]["items"]] == [
        "user-11",
        "user-10",
        "user-12",
    ]
    [request] = users.requests
    assert request.url.params.multi_items() == [("query", "ana"), ("limit", "3")]


def test_ManagerSemTelefoneNemEmailSaiSoComIdENome(
    api: ContractContext, users: UsersApiStub
) -> None:
    users.items = [JULIANA]

    response = api.client.get(MANAGERS_PATH, headers=api.headers())

    assert response.json()["data"]["items"] == [{"id": "user-11", "name": "Juliana Andrade"}]


def test_ManagersComListaVaziaDevolve200SemItens(
    api: ContractContext, users: UsersApiStub
) -> None:
    users.items = []

    response = api.client.get(MANAGERS_PATH, params={"query": "zz"}, headers=api.headers())

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"items": []}}


def test_ChamadaAoServicoDeUsuariosNaoLevaOAccessToken(
    api: ContractContext, users: UsersApiStub
) -> None:
    api.client.get(MANAGERS_PATH, headers=api.headers(ADMIN_TOKEN))

    [request] = users.requests
    assert "Authorization" not in request.headers
    assert ADMIN_TOKEN not in str(request.headers)


@pytest.mark.parametrize("failure", ["down", "slow"])
def test_ServicoDeUsuariosIndisponivelOuSemRespostaRetorna503(
    api: ContractContext, users: UsersApiStub, failure: str
) -> None:
    setattr(users, failure, True)

    response = api.client.get(MANAGERS_PATH, headers=api.headers())

    assert response.status_code == 503
    assert response.json()["success"] is False
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


@pytest.mark.parametrize("limit", ["0", "51", "abc", "1.5", "-1", ""])
def test_LimitInvalidoRetorna400SemChamarOServicoDeUsuarios(
    api: ContractContext, users: UsersApiStub, limit: str
) -> None:
    response = api.client.get(MANAGERS_PATH, params={"limit": limit}, headers=api.headers())

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "limit"}
    assert users.requests == []


@pytest.mark.parametrize("limit", ["1", "50"])
def test_LimitNasBordasEAceito(api: ContractContext, users: UsersApiStub, limit: str) -> None:
    response = api.client.get(MANAGERS_PATH, params={"limit": limit}, headers=api.headers())

    assert response.status_code == 200
    assert users.requests[0].url.params["limit"] == limit


def test_QueryAcimaDoLimiteDoServicoDeUsuariosRetorna400(
    api: ContractContext, users: UsersApiStub
) -> None:
    response = api.client.get(MANAGERS_PATH, params={"query": "a" * 255}, headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "query"}
    assert users.requests == []


# Gerais


@pytest.mark.parametrize("path", [FORM_OPTIONS_PATH, MANAGERS_PATH])
def test_ParametroDesconhecidoRetorna400SemEcoarOValor(
    api: ContractContext, users: UsersApiStub, path: str
) -> None:
    response = api.client.get(path, params={"pagina": "valor-secreto"}, headers=api.headers())

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert "valor-secreto" not in response.text
    assert users.requests == []


@pytest.mark.parametrize("path", [FORM_OPTIONS_PATH, MANAGERS_PATH])
def test_SemLeituraDePropriedadesRetorna403(
    api: ContractContext, users: UsersApiStub, path: str
) -> None:
    response = api.client.get(path, headers=api.headers(WITHOUT_PROPERTY_READ_TOKEN))

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": "structures.properties.read"}
    assert users.requests == []


@pytest.mark.parametrize("path", [FORM_OPTIONS_PATH, MANAGERS_PATH])
def test_TokenInvalidoRetorna401EPermissaoIndisponivelRetorna503(
    api: ContractContext, path: str
) -> None:
    assert api.client.get(path, headers=api.headers(INVALID_TOKEN)).status_code == 401
    assert api.client.get(path).status_code == 401

    unavailable = api.client.get(path, headers=api.headers(UNAVAILABLE_TOKEN))
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "SERVICE_UNAVAILABLE"


@pytest.mark.parametrize("path", [FORM_OPTIONS_PATH, MANAGERS_PATH])
def test_RotasNaoSaoTratadasComoIdentificadorDePropriedade(
    api: ContractContext, path: str
) -> None:
    response = api.client.get(path, headers=api.headers())

    assert response.status_code == 200
    assert "PROPERTY_NOT_FOUND" not in response.text


def test_DetalheDePropriedadeExistenteContinuaFuncionando(api: ContractContext) -> None:
    created = api.create()

    response = api.client.get(f"/api/v1/properties/{created['id']}", headers=api.headers())

    assert response.status_code == 200
    assert response.json()["data"]["id"] == created["id"]
