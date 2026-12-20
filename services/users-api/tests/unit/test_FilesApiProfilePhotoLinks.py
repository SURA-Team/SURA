"""Cliente de `linkFile` da foto de perfil (TASK-USER-021, ADR-015)."""

from __future__ import annotations

import httpx
import pytest

from users_api.application.errors import InvalidFieldError, ProfilePhotoUnavailableError
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from users_api.infrastructure.clients.files_api_profile_photo_links import (
    FilesApiProfilePhotoLinksClient,
)


def _client(handler, retries: int = 1) -> FilesApiProfilePhotoLinksClient:
    return FilesApiProfilePhotoLinksClient(
        client=httpx.Client(base_url="http://files/api/v1", transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30),
        max_retries=retries,
    )


def test_VinculoUsaPutComUserProfileTokenECorrelacao() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(204)

    _client(handler).for_request("token-1", "corr-1").link("file-1", "user-1")

    [request] = requests
    assert request.method == "PUT"
    assert request.url.path == "/api/v1/files/file-1/links/userProfile/user-1"
    assert request.headers["Authorization"] == "Bearer token-1"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def test_IdentificadorComBarraOuPontoFicaNumSoSegmento() -> None:
    paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        paths.append(request.url.raw_path.decode())
        return httpx.Response(204)

    _client(handler).link("../x", "user-1", "t", None)

    assert paths == ["/api/v1/files/%2E%2E%2Fx/links/userProfile/user-1"]


@pytest.mark.parametrize("status_code", [400, 404])
def test_ArquivoInexistenteOuRecusadoViraCampoInvalido(status_code: int) -> None:
    with pytest.raises(InvalidFieldError) as exc_info:
        _client(lambda request: httpx.Response(status_code)).link("file-1", "user-1", "t", None)

    assert exc_info.value.field == "photoFileId"


def test_ErroDoServidorETentadoDeNovoEViraIndisponivel() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    with pytest.raises(ProfilePhotoUnavailableError):
        _client(handler).link("file-1", "user-1", "t", None)

    assert len(calls) == 2


def test_FalhaDeRedeViraIndisponivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("sem rede")

    with pytest.raises(ProfilePhotoUnavailableError):
        _client(handler).link("file-1", "user-1", "t", None)


def test_CircuitoAbertoNaoChamaOServico() -> None:
    calls: list[int] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    client = _client(handler, retries=0)
    for _ in range(2):
        with pytest.raises(ProfilePhotoUnavailableError):
            client.link("file-1", "user-1", "t", None)

    with pytest.raises(ProfilePhotoUnavailableError):
        client.link("file-1", "user-1", "t", None)

    assert len(calls) == 2


def test_RecusaDoTokenViraIndisponivelSemAbrirOCircuito() -> None:
    client = _client(lambda request: httpx.Response(401), retries=0)
    for _ in range(3):
        with pytest.raises(ProfilePhotoUnavailableError):
            client.link("file-1", "user-1", "t", None)
