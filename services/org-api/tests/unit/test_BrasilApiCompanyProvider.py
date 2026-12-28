"""Cliente da BrasilAPI para a consulta de empresa por CNPJ (TASK-ORG-054, ADR-033, HLD 5.4)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from org_api.application.ports.company_lookup import CompanyProviderUnavailableError
from org_api.domain.company import CompanyLookup
from org_api.infrastructure.clients import BrasilApiCompanyProvider, CircuitBreaker
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog

Handler = Callable[[httpx.Request], httpx.Response]

CNPJ = "12345678000195"

# Recorte da resposta da BrasilAPI: o adaptador le so os dois nomes e descarta o resto.
EMPRESA: dict[str, Any] = {
    "cnpj": CNPJ,
    "razao_social": "HOTEL EXEMPLO LTDA",
    "nome_fantasia": "Hotel Exemplo",
    "logradouro": "AVENIDA CENTRAL",
    "qsa": [{"nome_socio": "FULANO DE TAL", "cnpj_cpf_do_socio": "***123456**"}],
}


def _provider(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    max_retries: int = 1,
    failure_log: DependencyFailureLog | None = None,
) -> BrasilApiCompanyProvider:
    return BrasilApiCompanyProvider(
        client=httpx.Client(
            base_url="https://brasilapi.exemplo/api", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=max_retries,
        failure_log=failure_log,
    )


def _json(body: Any, status_code: int = 200) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=body)

    return handler


def test_ConsultaOCnpjSemCredencialNemCorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json=EMPRESA)

    company = _provider(handler).find(CNPJ, "corr-1")

    assert company == CompanyLookup(document=CNPJ, suggested_name="Hotel Exemplo")
    [request] = seen
    assert request.method == "GET"
    assert request.url.path == f"/api/cnpj/v1/{CNPJ}"
    assert request.url.query == b""
    # ADR-033: so o CNPJ sai do SURA.
    assert "Authorization" not in request.headers
    assert "X-Correlation-ID" not in request.headers


def test_ConsultaOCnpjComLetrasEmMaiusculas() -> None:
    """CNPJ com letras ja validado pela rota (SPEC-021, pesquisa D7)."""

    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={**EMPRESA, "cnpj": "12ABC34501DE35"})

    company = _provider(handler).find("12ABC34501DE35", None)

    assert company == CompanyLookup(document="12ABC34501DE35", suggested_name="Hotel Exemplo")
    [request] = seen
    assert request.url.path == "/api/cnpj/v1/12ABC34501DE35"


@pytest.mark.parametrize("trade_name", ["", "   ", None])
def test_SemNomeFantasiaSugereARazaoSocial(trade_name: str | None) -> None:
    company = _provider(_json({**EMPRESA, "nome_fantasia": trade_name})).find(CNPJ, None)

    assert company == CompanyLookup(document=CNPJ, suggested_name="HOTEL EXEMPLO LTDA")


def test_TiraOsEspacosDoNomeSugerido() -> None:
    company = _provider(_json({**EMPRESA, "nome_fantasia": "  Hotel Exemplo  "})).find(CNPJ, None)

    assert company is not None
    assert company.suggested_name == "Hotel Exemplo"


def test_SemNenhumNomeSugereNulo() -> None:
    body = {**EMPRESA, "nome_fantasia": None, "razao_social": ""}

    assert _provider(_json(body)).find(CNPJ, None) == CompanyLookup(
        document=CNPJ, suggested_name=None
    )


@pytest.mark.parametrize("status_code", [400, 404])
def test_RecusaDaBrasilApiEEmpresaNaoEncontradaSemAbrirOCircuito(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    provider = _provider(_json({"message": "CNPJ nao encontrado"}, status_code), breaker)

    assert provider.find(CNPJ, None) is None
    assert provider.find(CNPJ, None) is None
    assert not breaker.is_open


@pytest.mark.parametrize("status_code", [429, 500, 503])
def test_ExcessoDeConsultasOuFalhaDoServidorEIndisponibilidade(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    provider = _provider(_json({"message": "erro"}, status_code), breaker, max_retries=0)

    with pytest.raises(CompanyProviderUnavailableError):
        provider.find(CNPJ, None)

    assert breaker.is_open


def test_RepeteUmaVezDepoisDeFalhaDoServidor() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, json=EMPRESA)

    company = _provider(handler).find(CNPJ, None)

    assert company is not None and company.suggested_name == "Hotel Exemplo"
    assert len(calls) == 2


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectError("sem internet"),
        httpx.ReadTimeout("sem resposta no tempo limite"),
    ],
)
def test_FalhaDeRedeOuTempoLimiteRepeteEDepoisFicaIndisponivel(error: httpx.HTTPError) -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise error

    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    with pytest.raises(CompanyProviderUnavailableError):
        _provider(handler, breaker).find(CNPJ, None)

    assert len(calls) == 2
    assert breaker.is_open


@pytest.mark.parametrize(
    "body",
    [
        ["nao", "e", "objeto"],
        {**EMPRESA, "nome_fantasia": 123},
        {**EMPRESA, "razao_social": {"nome": "x"}},
    ],
)
def test_RespostaForaDoFormatoEIndisponibilidade(body: Any) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    with pytest.raises(CompanyProviderUnavailableError):
        _provider(_json(body), breaker).find(CNPJ, None)

    assert breaker.is_open


def test_CircuitoAbertoNaoChamaABrasilApi() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    provider = _provider(handler, breaker, max_retries=0)

    with pytest.raises(CompanyProviderUnavailableError):
        provider.find(CNPJ, None)
    with pytest.raises(CompanyProviderUnavailableError):
        provider.find(CNPJ, None)

    assert len(calls) == 1


@pytest.mark.parametrize(
    "document", ["1234567800019", "12.345.678/0001-95", "12abc34501de35", "../outra-rota"]
)
def test_CnpjForaDoFormatoNaoChamaABrasilApi(document: str) -> None:
    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover
        raise AssertionError("nao deveria chamar a BrasilAPI")

    with pytest.raises(ValueError):
        _provider(handler).find(document, None)


def test_FalhaVaiParaOLogComCorrelacaoESemOCnpj(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.brasilapi")
    failure_log = DependencyFailureLog("brasilapi", logger=logger)
    provider = _provider(_json({"message": "erro"}, 503), max_retries=0, failure_log=failure_log)

    with (
        caplog.at_level(logging.WARNING, logger="teste.brasilapi"),
        pytest.raises(CompanyProviderUnavailableError),
    ):
        provider.find(CNPJ, "corr-1")

    [record] = caplog.records
    entry = json.loads(record.getMessage())
    assert entry["dependency"] == "brasilapi"
    assert entry["reason"] == "http_status"
    assert entry["statusCode"] == 503
    assert entry["correlationId"] == "corr-1"
    assert CNPJ not in record.getMessage()


def test_RespostaComSociosNaoVaiParaOLog(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.brasilapi.socios")
    failure_log = DependencyFailureLog("brasilapi", logger=logger)
    body = {**EMPRESA, "nome_fantasia": 1}

    with (
        caplog.at_level(logging.WARNING, logger="teste.brasilapi.socios"),
        pytest.raises(CompanyProviderUnavailableError),
    ):
        _provider(_json(body), failure_log=failure_log).find(CNPJ, None)

    [record] = caplog.records
    assert "FULANO" not in record.getMessage()
    assert CNPJ not in record.getMessage()
