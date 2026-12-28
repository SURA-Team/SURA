"""Cliente de issueFileReadUrl do Servico de Arquivos (TASK-ORG-001, ADR-015, HLD 5.4)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.photo_url_resolver import PhotoUrlUnavailableError
from org_api.infrastructure.clients import (
    CircuitBreaker,
    FilesApiPhotoUrlResolver,
    FilesApiReadUrlClient,
)
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog

Handler = Callable[[httpx.Request], httpx.Response]

READ_URL = "https://armazenamento.exemplo.com/arquivos/file-001?assinatura=exemplo"


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    base_url: str = "http://files-api/api/v1",
    failure_log: DependencyFailureLog | None = None,
) -> FilesApiReadUrlClient:
    return FilesApiReadUrlClient(
        client=httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler)),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        failure_log=failure_log,
    )


def _ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200,
        json={"success": True, "data": {"url": READ_URL, "expiresAt": "2026-10-06T13:15:00Z"}},
    )


def _resolver(
    client: FilesApiReadUrlClient,
    correlation_id: str | None = "corr-1",
) -> FilesApiPhotoUrlResolver:
    return client.for_request("token-usuario", correlation_id)


def test_ResolveAUrlDeLeituraComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(request)

    assert _resolver(_client(handler)).resolve_read_url("file-001") == READ_URL
    [request] = seen
    assert request.method == "GET"
    assert request.url.path == "/api/v1/files/file-001/read-url"
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_BaseSemPrefixoChamaARotaDoMock() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.path)
        return _ok(request)

    _resolver(_client(handler, base_url="http://toxiproxy:8668")).resolve_read_url("file-001")

    assert seen == ["/files/file-001/read-url"]


def test_IdentificadorVazioNaoChamaOServico() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("nao deveria chamar")

    assert _resolver(_client(handler)).resolve_read_url("") is None


@pytest.mark.parametrize("file_id", ["../users", "..", "a/b", "a?b#c"])
def test_IdentificadorEUmUnicoSegmentoDaRota(file_id: str) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(request)

    _resolver(_client(handler)).resolve_read_url(file_id)

    raw_path = seen[0].url.raw_path.decode()
    segments = raw_path.removeprefix("/api/v1/").split("/")
    assert segments[0] == "files"
    assert segments[2] == "read-url"
    assert len(segments) == 3
    assert "?" not in raw_path


@pytest.mark.parametrize("status_code", [404, 409])
def test_ArquivoSemConteudoDevolveNoneSemAbrirOCircuito(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(status_code, json={}), breaker)

    assert _resolver(client).resolve_read_url("file-001") is None
    assert not breaker.is_open


def test_RepeteUmaVezDepoisDeFalhaDeRede() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ConnectError("queda", request=request)
        return _ok(request)

    assert _resolver(_client(handler)).resolve_read_url("file-001") == READ_URL
    assert len(attempts) == 2


def test_TimeoutNasDuasTentativasTornaAUrlIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ReadTimeout("lento", request=request)

    with pytest.raises(PhotoUrlUnavailableError):
        _resolver(_client(handler)).resolve_read_url("file-001")

    assert len(attempts) == 2


def test_Erro5xxERepetidoEDepoisIndisponivel() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        return httpx.Response(503, json={})

    with pytest.raises(PhotoUrlUnavailableError):
        _resolver(_client(handler)).resolve_read_url("file-001")

    assert len(attempts) == 2


def test_CircuitoAbreDepoisDoLimiteEOServicoDeixaDeSerChamado() -> None:
    attempts: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(1)
        raise httpx.ConnectError("queda", request=request)

    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    resolver = _resolver(_client(handler, breaker))

    for _ in range(3):
        with pytest.raises(PhotoUrlUnavailableError):
            resolver.resolve_read_url("file-001")

    assert breaker.is_open
    assert len(attempts) == 4  # duas chamadas com retentativa; a terceira nem sai


def test_FileIdRecusadoSaiSemUrlSemAbrirOCircuito() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(400, json={}), breaker)

    assert _resolver(client).resolve_read_url("id-invalido") is None
    assert not breaker.is_open


@pytest.mark.parametrize("status_code", [401, 403])
def test_Recusa4xxEIndisponivelSemAbrirOCircuito(status_code: int) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(status_code, json={}), breaker)

    with pytest.raises(PhotoUrlUnavailableError):
        _resolver(client).resolve_read_url("file-001")

    assert not breaker.is_open


@pytest.mark.parametrize(
    "body",
    [
        {"success": True, "data": {"url": "", "expiresAt": "2026-10-06T13:15:00Z"}},
        {"success": True, "data": {"url": "javascript:alert(1)"}},
        {"success": True, "data": {"url": 1}},
        {"success": True, "data": {}},
        {"success": True},
    ],
)
def test_RespostaForaDoContratoEFalhaDoServico(body: object) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _client(lambda request: httpx.Response(200, json=body), breaker)

    with pytest.raises(PhotoUrlUnavailableError):
        _resolver(client).resolve_read_url("file-001")

    assert breaker.is_open


def test_SemCorrelacaoNaoEnviaOCabecalho() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _ok(request)

    _resolver(_client(handler), correlation_id=None).resolve_read_url("file-001")

    assert "X-Correlation-ID" not in seen[0].headers


def test_FalhaERegistradaNoLogTecnicoSemOToken(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.files_api")
    failure_log = DependencyFailureLog("files-api", logger=logger)
    client = _client(lambda request: httpx.Response(503, json={}), failure_log=failure_log)

    with (
        caplog.at_level(logging.WARNING, logger="teste.files_api"),
        pytest.raises(PhotoUrlUnavailableError),
    ):
        _resolver(client).resolve_read_url("file-001")

    [record] = caplog.records
    entry = json.loads(record.getMessage())
    assert entry["dependency"] == "files-api"
    assert entry["reason"] == "http_status"
    assert entry["statusCode"] == 503
    assert entry["correlationId"] == "corr-1"
    assert "token-usuario" not in record.getMessage()
