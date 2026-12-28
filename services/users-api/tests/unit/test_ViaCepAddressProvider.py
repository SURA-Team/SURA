"""Cliente do ViaCEP com transporte HTTP simulado (TASK-USER-016, ADR-027)."""

from __future__ import annotations

import logging

import httpx
import pytest

from users_api.application.ports.address_lookup import AddressProviderUnavailableError
from users_api.domain.address import Address
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    DEPENDENCY_LOGGER_NAME,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.viacep_address_provider import (
    ViaCepAddressProvider,
)

FOUND = {
    "cep": "80010-000",
    "logradouro": "Rua XV de Novembro",
    "complemento": "até 532/533",
    "unidade": "",
    "bairro": "Centro",
    "localidade": "Curitiba",
    "uf": "PR",
    "estado": "Paraná",
    "ibge": "4106902",
    "ddd": "41",
}


def _provider(handler, max_retries: int = 1, threshold: int = 5) -> ViaCepAddressProvider:
    client = httpx.Client(
        base_url="https://viacep.test/ws", transport=httpx.MockTransport(handler)
    )
    return ViaCepAddressProvider(
        client, CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30), max_retries
    )


def test_EnviaSoOCepEDevolveOEndereco() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=FOUND)

    address = _provider(handler).find("80010000")

    assert address == Address("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR")
    [request] = requests
    assert request.method == "GET"
    assert str(request.url) == "https://viacep.test/ws/80010000/json/"
    assert request.url.query == b""
    assert request.content == b""
    # Nenhum dado de quem chama: sem Bearer, sem correlacao e sem cookie.
    sent = {name.lower() for name in request.headers}
    assert sent.isdisjoint({"authorization", "x-correlation-id", "cookie"})


@pytest.mark.parametrize("erro", [True, "true"])
def test_ErroDoViaCepEhCepNaoEncontrado(erro: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"erro": erro})

    assert _provider(handler).find("99999999") is None


def test_CepGeralDeCidadeTemLogradouroEBairroVazios() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        payload = {**FOUND, "logradouro": "", "bairro": "", "localidade": "Bituruna"}
        return httpx.Response(200, json=payload)

    address = _provider(handler).find("84640000")

    assert address == Address("84640000", "", "", "Bituruna", "PR")


def test_RecusaCepForaDoFormatoSemChamar() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar o ViaCEP")

    with pytest.raises(ValueError):
        _provider(handler).find("../admin")


def test_TimeoutTentaDeNovoEViraIndisponibilidade() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    with pytest.raises(AddressProviderUnavailableError):
        _provider(handler, max_retries=1).find("80010000")
    assert calls == 2


def test_RetentativaDepoisDoTimeoutDevolveOEndereco() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectTimeout("tempo esgotado", request=request)
        return httpx.Response(200, json=FOUND)

    assert _provider(handler).find("80010000") is not None
    assert calls == 2


def test_FalhasSeguidasAbremOCircuitoEOViaCepDeixaDeSerChamado() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    provider = _provider(handler, max_retries=0, threshold=3)
    for _ in range(3):
        with pytest.raises(AddressProviderUnavailableError):
            provider.find("80010000")
    assert calls == 3

    with pytest.raises(AddressProviderUnavailableError):
        provider.find("80010000")
    assert calls == 3


@pytest.mark.parametrize("status_code", [500, 503, 429])
def test_ErroDoServidorOuBloqueioContaComoFalhaDoCircuito(status_code: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code)

    provider = _provider(handler, max_retries=0, threshold=1)
    with pytest.raises(AddressProviderUnavailableError):
        provider.find("80010000")
    with pytest.raises(AddressProviderUnavailableError):
        provider.find("80010000")
    assert calls == 1


def test_Http400NaoAbreOCircuito() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(400, text="Bad Request")

    provider = _provider(handler, max_retries=0, threshold=1)
    for _ in range(2):
        with pytest.raises(AddressProviderUnavailableError):
            provider.find("80010000")
    assert calls == 2


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {"logradouro": "Rua"},
        {**FOUND, "uf": "Paraná"},
        {**FOUND, "localidade": ""},
        {**FOUND, "bairro": None},
    ],
)
def test_RespostaForaDoFormatoEhIndisponibilidade(payload: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=payload)

    with pytest.raises(AddressProviderUnavailableError):
        _provider(handler).find("80010000")


def test_RespostaQueNaoEhJsonEhIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>")

    with pytest.raises(AddressProviderUnavailableError):
        _provider(handler).find("80010000")


def test_LogDaFalhaNaoLevaOCep(monkeypatch: pytest.MonkeyPatch) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    records: list[str] = []

    class Collect(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            records.append(record.getMessage())

    collector = Collect()
    logger = logging.getLogger(DEPENDENCY_LOGGER_NAME)
    # O fileConfig do Alembic, em outro teste, desliga os loggers ja criados.
    monkeypatch.setattr(logger, "disabled", False)
    logger.addHandler(collector)
    try:
        with pytest.raises(AddressProviderUnavailableError):
            _provider(handler, max_retries=0).find("80010000")
    finally:
        logger.removeHandler(collector)

    [record] = records
    assert '"dependency": "viacep"' in record
    assert "80010000" not in record
