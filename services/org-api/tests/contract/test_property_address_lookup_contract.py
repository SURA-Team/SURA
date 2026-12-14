"""Contrato de lookupPropertyAddressByPostalCode (SPEC-005, historia 2; ADR-027 e DOC-058).

O ViaCEP e simulado por um transporte HTTP, com o cliente HTTP real (limite 1 do ADR-021).
Pelo ADR-021, o resultado nao demonstra sozinho a integracao com o provedor real.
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
    ContractPermissionResolver,
    contract_context,
)

from org_api.api.dependencies import get_address_provider, get_permission_resolver
from org_api.domain.permissions import (
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.clients import CircuitBreaker, ViaCepAddressProvider
from org_api.main import app

PATH = "/api/v1/properties/address-lookup"
CEP = "80010000"
CREATE_ONLY_TOKEN = "token-so-cadastro"
UPDATE_ONLY_TOKEN = "token-so-edicao"

ENDERECO: dict[str, Any] = {
    "cep": "80010-000",
    "logradouro": "Rua XV de Novembro",
    "complemento": "até 532/533",
    "bairro": "Centro",
    "localidade": "Curitiba",
    "uf": "PR",
    "estado": "Paraná",
    "ibge": "4106902",
}


class ViaCepStub:
    """ViaCEP simulado no transporte HTTP (`GET /ws/{cep}/json/`)."""

    def __init__(self) -> None:
        self.addresses: dict[str, dict[str, Any]] = {CEP: ENDERECO}
        self.failure: httpx.HTTPError | None = None
        self.status_code: int | None = None
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.failure is not None:
            raise self.failure
        if self.status_code is not None:
            return httpx.Response(self.status_code)

        postal_code = request.url.path.split("/")[-3]
        address = self.addresses.get(postal_code)
        if address is None:
            return httpx.Response(200, json={"erro": "true"})
        return httpx.Response(200, json=address)


@pytest.fixture
def viacep() -> ViaCepStub:
    return ViaCepStub()


@pytest.fixture
def breaker() -> CircuitBreaker:
    return CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30)


@pytest.fixture
def api(viacep: ViaCepStub, breaker: CircuitBreaker) -> Iterator[ContractContext]:
    provider = ViaCepAddressProvider(
        client=httpx.Client(
            base_url="https://viacep.exemplo/ws", transport=httpx.MockTransport(viacep)
        ),
        circuit_breaker=breaker,
    )
    for context in contract_context():
        resolver = _ResolverComCadastroOuEdicao(context.resolver)
        app.dependency_overrides[get_address_provider] = lambda: provider
        app.dependency_overrides[get_permission_resolver] = _always(resolver)
        yield context


def _always(value: object):  # type: ignore[no-untyped-def]
    """Dependencia sem parametros que devolve sempre `value`."""

    return lambda: value


class _ResolverComCadastroOuEdicao:
    """Acrescenta aos tokens do contrato quem tem so cadastro ou so edicao (cenario 6)."""

    def __init__(self, base: ContractPermissionResolver) -> None:
        self._base = base

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if access_token == CREATE_ONLY_TOKEN:
            return _principal("cadastro-1", PROPERTIES_READ, PROPERTIES_CREATE)
        if access_token == UPDATE_ONLY_TOKEN:
            return _principal("edicao-1", PROPERTIES_READ, PROPERTIES_UPDATE)
        return self._base.resolve(access_token, correlation_id)


def _principal(user_id: str, *codes: str) -> Principal:
    return Principal(user_id=user_id, permissions=tuple(GrantedPermission(c) for c in codes))


def _lookup(api: ContractContext, token: str = ADMIN_TOKEN, **params: str) -> httpx.Response:
    return api.client.get(PATH, params=params, headers=api.headers(token))


def _assert_address_not_found(response: httpx.Response) -> None:
    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ADDRESS_NOT_FOUND"
    # Mensagem do exemplo do contrato; o motivo da falha fica so no log.
    assert body["error"]["message"] == (
        "Não encontramos o endereço deste CEP. Preencha os dados manualmente."
    )
    assert body["error"].get("details", {}) == {}


# Cenario 1: CEP encontrado, com e sem mascara


@pytest.mark.parametrize("postal_code", [CEP, "80010-000"])
def test_CepEncontradoDevolveOEndereco(
    api: ContractContext, viacep: ViaCepStub, postal_code: str
) -> None:
    response = _lookup(api, postalCode=postal_code)

    assert response.status_code == 200
    # Envelope sem campos extras (additionalProperties: false do contrato).
    assert response.json() == {
        "success": True,
        "data": {
            "postalCode": CEP,
            "street": "Rua XV de Novembro",
            "district": "Centro",
            "city": "Curitiba",
            "stateCode": "PR",
        },
    }
    [request] = viacep.requests
    assert request.url.path == f"/ws/{CEP}/json/"
    # ADR-027: so o CEP sai do SURA; o token do usuario nao vai ao ViaCEP.
    assert "Authorization" not in request.headers
    assert "X-Correlation-ID" not in request.headers


def test_CepGeralDeCidadeDevolveLogradouroEBairroVazios(
    api: ContractContext, viacep: ViaCepStub
) -> None:
    viacep.addresses["84640000"] = {
        **ENDERECO,
        "logradouro": "",
        "bairro": "",
        "localidade": "Bituruna",
    }

    response = _lookup(api, postalCode="84640-000")

    assert response.status_code == 200
    assert response.json()["data"] == {
        "postalCode": "84640000",
        "street": "",
        "district": "",
        "city": "Bituruna",
        "stateCode": "PR",
    }


# Cenario 3: nao encontrado, tempo limite e circuito aberto viram ADDRESS_NOT_FOUND


def test_CepNaoEncontradoEAddressNotFound(api: ContractContext) -> None:
    _assert_address_not_found(_lookup(api, postalCode="99999999"))


@pytest.mark.parametrize("status_code", [400, 429, 500, 503])
def test_RecusaOuFalhaDoViaCepEAddressNotFound(
    api: ContractContext, viacep: ViaCepStub, status_code: int
) -> None:
    viacep.status_code = status_code

    _assert_address_not_found(_lookup(api, postalCode=CEP))


@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("ViaCEP sem resposta no tempo limite"),
        httpx.ConnectError("sem acesso a internet"),
    ],
)
def test_ViaCepSemRespostaEAddressNotFound(
    api: ContractContext, viacep: ViaCepStub, failure: httpx.HTTPError
) -> None:
    viacep.failure = failure

    _assert_address_not_found(_lookup(api, postalCode=CEP))


def test_CircuitoAbertoEAddressNotFoundSemChamarOViaCep(
    api: ContractContext, viacep: ViaCepStub, breaker: CircuitBreaker
) -> None:
    for _ in range(5):
        breaker.record_failure()

    _assert_address_not_found(_lookup(api, postalCode=CEP))
    assert viacep.requests == []


# Cenario 4: CEP fora do formato da SPEC-021 e VALIDATION_ERROR sem consultar o ViaCEP


@pytest.mark.parametrize(
    "params",
    [
        {},
        {"postalCode": ""},
        {"postalCode": "8001"},
        {"postalCode": "800100000"},
        {"postalCode": "80010-00A"},
        {"postalCode": CEP, "extra": "1"},
    ],
)
def test_CepInvalidoOuParametroDesconhecidoEValidationError(
    api: ContractContext, viacep: ViaCepStub, params: dict[str, str]
) -> None:
    response = _lookup(api, **params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert viacep.requests == []


def test_CepInvalidoTrazOCampoEOMotivoSemEcoarOValor(
    api: ContractContext, viacep: ViaCepStub
) -> None:
    response = _lookup(api, postalCode="8001-999")

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {
        "field": "postalCode",
        "reason": "invalid_format",
    }
    assert "8001-999" not in response.text
    assert viacep.requests == []


# Cenario 6: basta uma das duas permissoes


@pytest.mark.parametrize("token", [CREATE_ONLY_TOKEN, UPDATE_ONLY_TOKEN, ADMIN_TOKEN])
def test_ComCadastroOuEdicaoAConsultaEPermitida(api: ContractContext, token: str) -> None:
    response = _lookup(api, token, postalCode=CEP)

    assert response.status_code == 200
    assert response.json()["data"]["city"] == "Curitiba"


def test_SemCadastroNemEdicaoEForbiddenSemChamarOViaCep(
    api: ContractContext, viacep: ViaCepStub
) -> None:
    response = _lookup(api, READER_TOKEN, postalCode=CEP)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {
        "requiredPermission": "structures.properties.create"
    }
    assert viacep.requests == []


def test_SemTokenERecusadoAntesDaValidacao(api: ContractContext, viacep: ViaCepStub) -> None:
    response = api.client.get(PATH, params={"postalCode": "invalido"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert viacep.requests == []


def test_TokenInvalidoERecusado(api: ContractContext, viacep: ViaCepStub) -> None:
    response = _lookup(api, INVALID_TOKEN, postalCode=CEP)

    assert response.status_code == 401
    assert viacep.requests == []


def test_RotaNaoEConfundidaComOIdentificadorDaPropriedade(api: ContractContext) -> None:
    # Declarada antes de `/{property_id}`: nao vira consulta de propriedade inexistente.
    response = _lookup(api, postalCode=CEP)

    assert response.status_code == 200
    assert response.json()["data"]["postalCode"] == CEP
