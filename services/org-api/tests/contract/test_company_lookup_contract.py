"""Contrato de lookupCompanyByDocument e criterios de aceite da TASK-ORG-054 (ADR-033).

A BrasilAPI e simulada por um transporte HTTP, com o cliente HTTP real (limite 1 do
ADR-021). Pelo ADR-021, o resultado nao demonstra sozinho a integracao com o provedor real.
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
    ContractContext,
    contract_context,
)

from org_api.api.dependencies import get_company_provider
from org_api.infrastructure.clients import BrasilApiCompanyProvider, CircuitBreaker
from org_api.main import app

PATH = "/api/v1/properties/company-lookup"
CNPJ = "12345678000195"

EMPRESA: dict[str, Any] = {
    "cnpj": CNPJ,
    "razao_social": "HOTEL EXEMPLO LTDA",
    "nome_fantasia": "Hotel Exemplo",
    "logradouro": "AVENIDA CENTRAL",
    "municipio": "CURITIBA",
    "qsa": [{"nome_socio": "FULANO DE TAL"}],
}


class BrasilApiStub:
    """BrasilAPI simulada no transporte HTTP (`GET /cnpj/v1/{cnpj}`)."""

    def __init__(self) -> None:
        self.companies: dict[str, dict[str, Any]] = {CNPJ: EMPRESA}
        self.failure: httpx.HTTPError | None = None
        self.status_code: int | None = None
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.failure is not None:
            raise self.failure
        if self.status_code is not None:
            return httpx.Response(self.status_code, json={"message": "erro"})

        document = request.url.path.rsplit("/", 1)[-1]
        company = self.companies.get(document)
        if company is None:
            return httpx.Response(
                404, json={"message": f"CNPJ {document} não encontrado.", "type": "not_found"}
            )
        return httpx.Response(200, json=company)


@pytest.fixture
def brasilapi() -> BrasilApiStub:
    return BrasilApiStub()


@pytest.fixture
def breaker() -> CircuitBreaker:
    return CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30)


@pytest.fixture
def api(brasilapi: BrasilApiStub, breaker: CircuitBreaker) -> Iterator[ContractContext]:
    provider = BrasilApiCompanyProvider(
        client=httpx.Client(
            base_url="https://brasilapi.exemplo/api", transport=httpx.MockTransport(brasilapi)
        ),
        circuit_breaker=breaker,
    )
    for context in contract_context():
        app.dependency_overrides[get_company_provider] = lambda: provider
        yield context


def _lookup(api: ContractContext, token: str = ADMIN_TOKEN, **params: str) -> httpx.Response:
    return api.client.get(PATH, params=params, headers=api.headers(token))


def _assert_company_not_found(response: httpx.Response) -> None:
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "COMPANY_NOT_FOUND"
    # Mensagem do exemplo do contrato; o motivo da falha fica so no log.
    assert body["error"]["message"] == (
        "Não encontramos os dados deste CNPJ. Preencha o nome manualmente."
    )
    assert body["error"].get("details", {}) == {}


# CNPJ encontrado


@pytest.mark.parametrize("document", [CNPJ, "12.345.678/0001-95"])
def test_CnpjEncontradoDevolveONomeSugerido(
    api: ContractContext, brasilapi: BrasilApiStub, document: str
) -> None:
    response = _lookup(api, document=document)

    assert response.status_code == 200
    # Envelope sem campos extras: so o CNPJ, so com os digitos, e o nome (additionalProperties).
    assert response.json() == {
        "success": True,
        "data": {"document": CNPJ, "suggestedName": "Hotel Exemplo"},
    }
    [request] = brasilapi.requests
    assert request.url.path == f"/api/cnpj/v1/{CNPJ}"
    # ADR-033: so o CNPJ sai do SURA; o token do usuario nao vai a BrasilAPI.
    assert "Authorization" not in request.headers
    assert "X-Correlation-ID" not in request.headers


def test_SemNomeFantasiaSugereARazaoSocial(api: ContractContext, brasilapi: BrasilApiStub) -> None:
    brasilapi.companies[CNPJ] = {**EMPRESA, "nome_fantasia": ""}

    response = _lookup(api, document=CNPJ)

    assert response.status_code == 200
    assert response.json()["data"] == {"document": CNPJ, "suggestedName": "HOTEL EXEMPLO LTDA"}


def test_SemNenhumNomeDevolveSuggestedNameNulo(
    api: ContractContext, brasilapi: BrasilApiStub
) -> None:
    brasilapi.companies[CNPJ] = {**EMPRESA, "nome_fantasia": None, "razao_social": ""}

    response = _lookup(api, document=CNPJ)

    assert response.status_code == 200
    assert response.json()["data"] == {"document": CNPJ, "suggestedName": None}


# CNPJ nao encontrado e provedor indisponivel: COMPANY_NOT_FOUND


def test_CnpjNaoEncontradoECompanyNotFound(api: ContractContext) -> None:
    _assert_company_not_found(_lookup(api, document="11222333000181"))


@pytest.mark.parametrize("status_code", [400, 429, 500, 503])
def test_RecusaOuFalhaDaBrasilApiECompanyNotFound(
    api: ContractContext, brasilapi: BrasilApiStub, status_code: int
) -> None:
    brasilapi.status_code = status_code

    _assert_company_not_found(_lookup(api, document=CNPJ))


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("BrasilAPI sem resposta no tempo limite"),
        httpx.ConnectError("sem acesso a internet"),
    ],
)
def test_BrasilApiSemRespostaECompanyNotFound(
    api: ContractContext, brasilapi: BrasilApiStub, failure: httpx.HTTPError
) -> None:
    brasilapi.failure = failure

    _assert_company_not_found(_lookup(api, document=CNPJ))


def test_CircuitoAbertoECompanyNotFoundSemChamarABrasilApi(
    api: ContractContext, brasilapi: BrasilApiStub, breaker: CircuitBreaker
) -> None:
    for _ in range(5):
        breaker.record_failure()

    _assert_company_not_found(_lookup(api, document=CNPJ))
    assert brasilapi.requests == []


# CNPJ invalido e parametros: VALIDATION_ERROR sem consultar a BrasilAPI (ADR-011)


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"document": ""},
        {"document": "1234567800019"},
        {"document": "123456780001900"},
        {"document": "12.345.678/0001-9A"},
        {"document": "12 345 678 0001 90"},
        {"document": CNPJ, "extra": "1"},
    ],
)
def test_CnpjInvalidoOuParametroDesconhecidoEValidationError(
    api: ContractContext, brasilapi: BrasilApiStub, params: dict[str, str]
) -> None:
    response = _lookup(api, **params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert brasilapi.requests == []


# Digito verificador e CNPJ com letras (SPEC-021, FR-003; pesquisa D7)


@pytest.mark.parametrize(
    ("document", "reason"),
    [
        ("12345678000190", "invalid_check_digit"),
        ("12.345.678/0001-90", "invalid_check_digit"),
        ("00000000000000", "invalid_check_digit"),
        ("12ABC34501DEA5", "invalid_format"),
    ],
)
def test_CnpjInvalidoTrazOMotivoENaoConsultaABrasilApi(
    api: ContractContext, brasilapi: BrasilApiStub, document: str, reason: str
) -> None:
    response = _lookup(api, document=document)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "document", "reason": reason}
    assert document not in response.text
    assert brasilapi.requests == []


@pytest.mark.parametrize("document", ["12ABC34501DE35", "12.abc.345/01de-35"])
def test_CnpjComLetrasVaiABrasilApiEmMaiusculas(
    api: ContractContext, brasilapi: BrasilApiStub, document: str
) -> None:
    brasilapi.companies["12ABC34501DE35"] = {**EMPRESA, "cnpj": "12ABC34501DE35"}

    response = _lookup(api, document=document)

    assert response.status_code == 200
    assert response.json()["data"] == {"document": "12ABC34501DE35", "suggestedName": "Hotel Exemplo"}
    [request] = brasilapi.requests
    assert request.url.path == "/api/cnpj/v1/12ABC34501DE35"


def test_CnpjComLetrasQueABrasilApiNaoReconheceECompanyNotFound(api: ContractContext) -> None:
    _assert_company_not_found(_lookup(api, document="12ABC34501DE35"))


# Autenticacao e permissao


def test_SemTokenERecusadoAntesDaValidacao(api: ContractContext, brasilapi: BrasilApiStub) -> None:
    response = api.client.get(PATH, params={"document": "invalido"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert brasilapi.requests == []


def test_TokenInvalidoERecusado(api: ContractContext, brasilapi: BrasilApiStub) -> None:
    response = _lookup(api, INVALID_TOKEN, document=CNPJ)

    assert response.status_code == 401
    assert brasilapi.requests == []


def test_SemPermissaoDeCadastroEForbidden(api: ContractContext, brasilapi: BrasilApiStub) -> None:
    response = _lookup(api, READER_TOKEN, document=CNPJ)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.properties.create"
    }
    assert brasilapi.requests == []


def test_RotaNaoEConfundidaComOIdentificadorDaPropriedade(api: ContractContext) -> None:
    # Declarada antes de `/{property_id}`: nao vira consulta de propriedade inexistente.
    response = _lookup(api, document=CNPJ)

    assert response.json()["data"]["suggestedName"] == "Hotel Exemplo"
