"""Cliente de linkFile e unlinkFile do Servico de Arquivos (TASK-ORG-022, ADR-015, HLD 5.4)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.photo_file_links import (
    FILE_NOT_FOUND,
    FILES_API_UNAVAILABLE,
    PhotoFileLinkError,
)
from org_api.infrastructure.clients import (
    CircuitBreaker,
    FilesApiPhotoFileLinks,
    FilesApiPhotoFileLinksClient,
)
from org_api.infrastructure.clients.dependency_failure_log import DependencyFailureLog
from org_api.infrastructure.clients.files_api_photo_file_links import (
    INVALID_FILE_ID,
    REQUEST_REJECTED,
)

Handler = Callable[[httpx.Request], httpx.Response]


def _client(
    handler: Handler,
    breaker: CircuitBreaker | None = None,
    failure_log: DependencyFailureLog | None = None,
    max_retries: int = 1,
) -> FilesApiPhotoFileLinksClient:
    return FilesApiPhotoFileLinksClient(
        client=httpx.Client(
            base_url="http://files-api/api/v1", transport=httpx.MockTransport(handler)
        ),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=max_retries,
        failure_log=failure_log,
    )


def _links(client: FilesApiPhotoFileLinksClient) -> FilesApiPhotoFileLinks:
    return client.for_request("token-usuario", "corr-1")


def _status(code: int) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(code)

    return handler


def test_VinculaComPutNaRotaDaPropriedadeComTokenECorrelacao() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(204)

    _links(_client(handler)).link("file-001", "property-1")

    [request] = seen
    assert request.method == "PUT"
    assert request.url.path == "/api/v1/files/file-001/links/property/property-1"
    assert request.headers["Authorization"] == "Bearer token-usuario"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_DesvinculaComDeleteNaMesmaRota() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(204)

    _links(_client(handler)).unlink("file-001", "property-1")

    [request] = seen
    assert request.method == "DELETE"
    assert request.url.path == "/api/v1/files/file-001/links/property/property-1"


def test_IdentificadorDoArquivoECodificadoComoUmSegmento() -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.raw_path.decode())
        return httpx.Response(204)

    _links(_client(handler)).link("../users", "property-1")

    assert seen == ["/api/v1/files/%2E%2E%2Fusers/links/property/property-1"]


def test_ArquivoInexistenteNoVinculoFalhaComFileNotFound() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    with pytest.raises(PhotoFileLinkError) as error:
        _links(_client(_status(404), breaker=breaker)).link("file-x", "property-1")

    assert error.value.reason == FILE_NOT_FOUND
    assert not breaker.is_open


def test_ArquivoInexistenteNoDesvinculoNaoEFalha() -> None:
    _links(_client(_status(404))).unlink("file-x", "property-1")


def test_IdentificadorRecusadoFalhaSemAbrirOCircuito() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    with pytest.raises(PhotoFileLinkError) as error:
        _links(_client(_status(400), breaker=breaker)).link("file x", "property-1")

    assert error.value.reason == INVALID_FILE_ID
    assert not breaker.is_open


def test_TokenRecusadoFalhaSemAbrirOCircuito() -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)

    with pytest.raises(PhotoFileLinkError) as error:
        _links(_client(_status(401), breaker=breaker)).unlink("file-001", "property-1")

    assert error.value.reason == REQUEST_REJECTED
    assert not breaker.is_open


def test_ErroDoServidorETentadoDeNovoEDepoisFalha() -> None:
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request.method)
        return httpx.Response(503)

    with pytest.raises(PhotoFileLinkError) as error:
        _links(_client(handler, max_retries=1)).link("file-001", "property-1")

    assert error.value.reason == FILES_API_UNAVAILABLE
    assert attempts == ["PUT", "PUT"]


def test_RetentativaRecuperaUmaFalhaDeRede() -> None:
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request.method)
        if len(attempts) == 1:
            raise httpx.ConnectError("fora do ar", request=request)
        return httpx.Response(204)

    _links(_client(handler, max_retries=1)).link("file-001", "property-1")

    assert attempts == ["PUT", "PUT"]


def test_FalhasSeguidasAbremOCircuitoESuspendemAsChamadas() -> None:
    attempts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        attempts.append(request.method)
        raise httpx.ConnectError("fora do ar", request=request)

    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30)
    links = _links(_client(handler, breaker=breaker, max_retries=0))

    for _ in range(2):
        with pytest.raises(PhotoFileLinkError):
            links.link("file-001", "property-1")

    assert breaker.is_open

    with pytest.raises(PhotoFileLinkError) as error:
        links.unlink("file-001", "property-1")

    assert error.value.reason == FILES_API_UNAVAILABLE
    assert attempts == ["PUT", "PUT"]


def test_FalhaVaiParaOLogEstruturadoSemToken(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.org022.vinculos")
    failure_log = DependencyFailureLog("files-api", logger=logger)

    with (
        caplog.at_level(logging.WARNING, logger=logger.name),
        pytest.raises(PhotoFileLinkError),
    ):
        _links(_client(_status(404), failure_log=failure_log)).link("file-x", "property-1")

    [record] = caplog.records
    payload = json.loads(record.getMessage())
    assert payload["dependency"] == "files-api"
    assert payload["reason"] == "http_status"
    assert payload["statusCode"] == 404
    assert payload["correlationId"] == "corr-1"
    assert "token-usuario" not in record.getMessage()
