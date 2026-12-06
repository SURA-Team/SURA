"""Cliente do ViaCEP do org-api, com transporte HTTP simulado (SPEC-005, D4; ADR-027, HLD 5.4)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from org_api.application.ports.address_lookup import AddressProviderUnavailableError
from org_api.domain.address import AddressLookup
from org_api.infrastructure.clients import CircuitBreaker, ViaCepAddressProvider
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog

Handler = Callable[[httpx.Request], httpx.Response]

CEP = "80010000"

FOUND: dict[str, Any] = {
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


def _provider(
    handler: Handler,
    max_retries: int = 1,
    threshold: int = 5,
    failure_log: DependencyFailureLog | None = None,
) -> ViaCepAddressProvider:
    return ViaCepAddressProvider(
        client=httpx.Client(
            base_url="https://viacep.exemplo/ws", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30),
        max_retries=max_retries,
        failure_log=failure_log,
    )


def _json(body: Any, status_code: int = 200) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=body)

    return handler


def test_EnviaSoOCepEDevolveOEndereco() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=FOUND)

    address = _provider(handler).find(CEP, "corr-1")

    assert address == AddressLookup(
        postal_code=CEP,
        street="Rua XV de Novembro",
        district="Centro",
        city="Curitiba",
        state_code="PR",
    )
    [request] = requests
    assert request.method == "GET"
    assert str(request.url) == f"https://viacep.exemplo/ws/{CEP}/json/"
    assert request.url.query == b""
    assert request.content == b""
    # Nenhum dado de quem chama: sem Bearer, sem correlacao e sem cookie (ADR-027).
    sent = {name.lower() for name in request.headers}
    assert sent.isdisjoint({"authorization", "x-correlation-id", "cookie"})


@pytest.mark.parametrize("erro", [True, "true"])
def test_ErroDoViaCepECepNaoEncontrado(erro: object) -> None:
    assert _provider(_json({"erro": erro})).find("99999999", None) is None


def test_CepGeralDeCidadeTemLogradouroEBairroVazios() -> None:
    payload = {**FOUND, "logradouro": "", "bairro": "", "localidade": "Bituruna"}

    address = _provider(_json(payload)).find("84640000", None)

    assert address == AddressLookup("84640000", "", "", "Bituruna", "PR")


def test_RecusaCepForaDoFormatoSemChamar() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar o ViaCEP")

    with pytest.raises(ValueError):
        _provider(handler).find("../admin", None)


def test_TempoLimiteTentaDeNovoUmaVezEViraIndisponibilidade() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    with pytest.raises(AddressProviderUnavailableError):
        _provider(handler, max_retries=1).find(CEP, None)
    assert calls == 2


def test_NovaTentativaDepoisDoTempoLimiteDevolveOEndereco() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ConnectTimeout("tempo esgotado", request=request)
        return httpx.Response(200, json=FOUND)

    assert _provider(handler).find(CEP, None) is not None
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
            provider.find(CEP, None)
    assert calls == 3

    with pytest.raises(AddressProviderUnavailableError):
        provider.find(CEP, None)
    assert calls == 3


@pytest.mark.parametrize("status_code", [500, 503, 429])
def test_ErroDoServidorOuBloqueioContaComoFalhaDoCircuito(status_code: int) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(status_code)

    provider = _provider(handler, max_retries=0, threshold=1)
    for _ in range(2):
        with pytest.raises(AddressProviderUnavailableError):
            provider.find(CEP, None)
    assert calls == 1


def test_Http400ViraIndisponibilidadeSemAbrirOCircuito() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(400, text="Bad Request")

    provider = _provider(handler, max_retries=0, threshold=1)
    for _ in range(2):
        with pytest.raises(AddressProviderUnavailableError):
            provider.find(CEP, None)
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
def test_RespostaForaDoFormatoEIndisponibilidade(payload: object) -> None:
    with pytest.raises(AddressProviderUnavailableError):
        _provider(_json(payload)).find(CEP, None)


def test_RespostaQueNaoEJsonEIndisponibilidade() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>")

    with pytest.raises(AddressProviderUnavailableError):
        _provider(handler).find(CEP, None)


def test_FalhaVaiParaOLogComCorrelacaoESemOCep(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.viacep")
    failure_log = DependencyFailureLog("viacep", logger=logger)
    provider = _provider(_json({}, 503), max_retries=0, failure_log=failure_log)

    with (
        caplog.at_level(logging.WARNING, logger="teste.viacep"),
        pytest.raises(AddressProviderUnavailableError),
    ):
        provider.find(CEP, "corr-1")

    [record] = caplog.records
    entry = json.loads(record.getMessage())
    assert entry["dependency"] == "viacep"
    assert entry["reason"] == "http_status"
    assert entry["statusCode"] == 503
    assert entry["correlationId"] == "corr-1"
    assert CEP not in record.getMessage()
    assert "80010-000" not in record.getMessage()


def test_CircuitoAbertoVaiParaOLogSemOCep(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.viacep.circuito")
    failure_log = DependencyFailureLog("viacep", logger=logger)

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("tempo esgotado", request=request)

    provider = _provider(handler, max_retries=0, threshold=1, failure_log=failure_log)
    with pytest.raises(AddressProviderUnavailableError):
        provider.find(CEP, None)
    caplog.clear()

    with (
        caplog.at_level(logging.WARNING, logger="teste.viacep.circuito"),
        pytest.raises(AddressProviderUnavailableError),
    ):
        provider.find(CEP, "corr-2")

    [record] = caplog.records
    entry = json.loads(record.getMessage())
    assert entry["reason"] == "circuit_open"
    assert CEP not in record.getMessage()
