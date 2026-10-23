"""`lookupAddressByPostalCode` do contrato de Usuarios (TASK-USER-016, ADR-027).

O ViaCEP e trocado por um transporte HTTP simulado, e o Redis por um duble em memoria:
os testes automatizados nao saem para a internet (decisao de 2026-10-22).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

import httpx
import pytest
from fastapi.testclient import TestClient

from users_api.api.dependencies import (
    get_address_lookup_service,
    get_permission_resolver,
)
from users_api.application.address_lookup_service import AddressLookupService
from users_api.application.ports.address_lookup import (
    CachedLookup,
    LookupRateLimiterUnavailableError,
    RateLimitDecision,
)
from users_api.application.ports.permission_resolver import AccessTokenRejectedError
from users_api.domain.permissions import Principal
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.viacep_address_provider import (
    ViaCepAddressProvider,
)
from users_api.main import app

PATH = "/api/v1/users/address-lookup"
AUTH = {"Authorization": "Bearer token-valido"}
VIACEP = {
    "80010000": {
        "cep": "80010-000",
        "logradouro": "Rua XV de Novembro",
        "bairro": "Centro",
        "localidade": "Curitiba",
        "uf": "PR",
    },
}


class FakeResolver:
    """Autenticacao sem permissao especifica: qualquer token valido basta."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        if access_token != "token-valido":
            raise AccessTokenRejectedError
        return Principal(permissions=(), user_id="user-1")


@dataclass
class MemoryCache:
    entries: dict[str, CachedLookup] = field(default_factory=dict)

    def get(self, postal_code: str) -> CachedLookup | None:
        return self.entries.get(postal_code)

    def put(self, postal_code: str, result: CachedLookup) -> None:
        self.entries[postal_code] = result


@dataclass
class MemoryLimiter:
    max_requests: int = 30
    available: bool = True
    counts: dict[str, int] = field(default_factory=dict)

    def hit(self, subject: str) -> RateLimitDecision:
        if not self.available:
            raise LookupRateLimiterUnavailableError
        self.counts[subject] = self.counts.get(subject, 0) + 1
        if self.counts[subject] > self.max_requests:
            return RateLimitDecision(False, 17)
        return RateLimitDecision(True)


@dataclass
class ViaCep:
    """ViaCEP simulado: grava as chamadas e pode ficar sem resposta."""

    timeout: bool = False
    requests: list[httpx.Request] = field(default_factory=list)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if self.timeout:
            raise httpx.ReadTimeout("tempo esgotado", request=request)
        postal_code = request.url.path.split("/")[-3]
        payload = VIACEP.get(postal_code, {"erro": "true"})
        return httpx.Response(200, json=payload)


@dataclass
class Harness:
    client: TestClient
    viacep: ViaCep
    limiter: MemoryLimiter
    cache: MemoryCache


@pytest.fixture
def harness() -> Iterator[Harness]:
    viacep = ViaCep()
    limiter = MemoryLimiter()
    cache = MemoryCache()
    service = AddressLookupService(
        provider=ViaCepAddressProvider(
            httpx.Client(base_url="https://viacep.test/ws", transport=httpx.MockTransport(viacep)),
            CircuitBreaker(failure_threshold=3, reset_timeout_seconds=30),
            max_retries=0,
        ),
        cache=cache,
        rate_limiter=limiter,
    )
    app.dependency_overrides[get_permission_resolver] = FakeResolver
    app.dependency_overrides[get_address_lookup_service] = lambda: service

    try:
        yield Harness(TestClient(app), viacep, limiter, cache)
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("postal_code", ["80010-000", "80010000"])
def test_CepEncontradoDevolveOEnderecoNoEnvelope(harness: Harness, postal_code: str) -> None:
    response = harness.client.get(PATH, params={"postalCode": postal_code}, headers=AUTH)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "postalCode": "80010000",
            "street": "Rua XV de Novembro",
            "district": "Centro",
            "city": "Curitiba",
            "state": "PR",
        },
    }


def test_SemTokenResponde401(harness: Harness) -> None:
    response = harness.client.get(PATH, params={"postalCode": "80010-000"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.viacep.requests == []


def test_TokenRecusadoResponde401(harness: Harness) -> None:
    response = harness.client.get(
        PATH, params={"postalCode": "80010-000"}, headers={"Authorization": "Bearer outro"}
    )

    assert response.status_code == 401


@pytest.mark.parametrize(
    "params",
    [
        {"postalCode": "123"},
        {"postalCode": "80010-0000"},
        {"postalCode": "8001O-000"},
        {"postalCode": "80.010-000"},
        {},
        {"postalCode": "80010-000", "extra": "1"},
    ],
)
def test_CepInvalidoResponde400SemChamarOViaCep(harness: Harness, params: dict[str, str]) -> None:
    response = harness.client.get(PATH, params=params, headers=AUTH)

    assert response.status_code == 400
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    # Sem ecoar o valor recebido (ADR-011).
    assert "123" not in response.text
    assert harness.viacep.requests == []
    assert harness.limiter.counts == {}


def test_CepRepetidoNaConsultaResponde400(harness: Harness) -> None:
    response = harness.client.get(
        f"{PATH}?postalCode=80010000&postalCode=80020000", headers=AUTH
    )

    assert response.status_code == 400
    assert harness.viacep.requests == []


def test_CepNaoEncontradoResponde404(harness: Harness) -> None:
    response = harness.client.get(PATH, params={"postalCode": "99999-999"}, headers=AUTH)

    assert response.status_code == 404
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "ADDRESS_NOT_FOUND"
    assert body["error"]["message"] == (
        "Não encontramos o endereço deste CEP. Preencha os dados manualmente."
    )


def test_ViaCepSemRespostaResponde404EAbreOCircuito(harness: Harness) -> None:
    harness.viacep.timeout = True

    for _ in range(4):
        response = harness.client.get(PATH, params={"postalCode": "80010-000"}, headers=AUTH)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "ADDRESS_NOT_FOUND"

    # Tres falhas abriram o circuito: a quarta consulta nao chamou o ViaCEP.
    assert len(harness.viacep.requests) == 3
    assert harness.cache.entries == {}


def test_SegundaConsultaVemDoCache(harness: Harness) -> None:
    for postal_code in ("80010-000", "80010000", "99999-999", "99999999"):
        harness.client.get(PATH, params={"postalCode": postal_code}, headers=AUTH)

    assert len(harness.viacep.requests) == 2


def test_AcimaDe30ConsultasPorMinutoResponde429(harness: Harness) -> None:
    for _ in range(30):
        response = harness.client.get(PATH, params={"postalCode": "80010-000"}, headers=AUTH)
        assert response.status_code == 200

    response = harness.client.get(PATH, params={"postalCode": "80010-000"}, headers=AUTH)

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "17"
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert body["error"]["message"] == "Muitas tentativas. Tente novamente mais tarde."
    assert harness.limiter.counts == {"user:user-1": 31}


def test_LimitadorForaDoArResponde503(harness: Harness) -> None:
    harness.limiter.available = False

    response = harness.client.get(PATH, params={"postalCode": "80010-000"}, headers=AUTH)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AUTH_RATE_LIMIT_UNAVAILABLE"
    assert harness.viacep.requests == []


def test_ChamadaAoViaCepLevaSoOCep(harness: Harness) -> None:
    harness.client.get(
        PATH,
        params={"postalCode": "80010-000"},
        headers={**AUTH, "X-Correlation-ID": "corr-1", "Cookie": "sessao=1"},
    )

    [request] = harness.viacep.requests
    assert str(request.url) == "https://viacep.test/ws/80010000/json/"
    sent = {name.lower() for name in request.headers}
    assert sent.isdisjoint({"authorization", "x-correlation-id", "cookie"})
    assert b"token-valido" not in request.content
