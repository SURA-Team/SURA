"""Token de servico de Arquivos na consulta de nomes (ADR-031; SPEC-001, R6; T077)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

from files_api.api.internal_auth import SERVICE_IDENTIFIER
from files_api.infrastructure.clients import CircuitBreaker, UsersApiLookupClient
from files_api.infrastructure.clients.dependency_failure_log import (
    SERVICE_TOKEN_UNAVAILABLE,
    DependencyFailureLog,
)
from files_api.infrastructure.clients.service_token import (
    SERVICE_ID,
    USERS_AUDIENCE,
    build_service_token_provider,
    build_service_token_requester,
)
from files_api.settings import FilesSettings

Handler = Callable[[httpx.Request], httpx.Response]
SECRET = "segredo-de-arquivos-de-teste-com-mais-de-32-caracteres"


class FakeTokens:
    """Auth API de mentira: emite `token-1`, `token-2`... e guarda os destinos pedidos."""

    def __init__(self) -> None:
        self.audiences: list[str] = []
        self.error: ServiceTokenUnavailableError | None = None

    def __call__(self, body: Any, correlation_id: str | None) -> Any:
        if self.error is not None:
            raise self.error
        self.audiences.append(body["audience"])
        return {"data": {"serviceToken": f"token-{len(self.audiences)}", "expiresIn": 900}}


class Capture(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.records: list[dict[str, Any]] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.records.append(json.loads(record.getMessage()))


def _lookup(
    handler: Handler,
    tokens: FakeTokens | None,
    capture: Capture | None = None,
    breaker: CircuitBreaker | None = None,
) -> UsersApiLookupClient:
    logger = logging.getLogger(f"tests.files.service_token.{id(handler)}")
    logger.handlers = [capture or Capture()]
    logger.propagate = False
    provider = None
    if tokens is not None:
        # Sem a espera depois de falha, testada no sura-common.
        provider = ServiceTokenProvider(
            service_id=SERVICE_ID,
            service_secret=SECRET,
            request_token=tokens,
            failure_backoff_seconds=0,
        )
    return UsersApiLookupClient(
        client=httpx.Client(base_url="http://users", transport=httpx.MockTransport(handler)),
        circuit_breaker=breaker or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
        failure_log=DependencyFailureLog("users-api", logger=logger),
        service_tokens=provider,
    )


def _recording(status: int = 200) -> tuple[Handler, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(status, json={"data": {"items": [{"id": "u", "name": "Ana"}]}})

    return handler, seen


def test_IdentificadorEOMesmoDasRotasInternas() -> None:
    assert SERVICE_ID == SERVICE_IDENTIFIER


def test_SemSegredoNaoHaProvedor() -> None:
    assert build_service_token_provider(FilesSettings()) is None


def test_ComSegredoOProvedorPedeComOIdentificadorDeArquivos() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json={"success": True, "data": {"serviceToken": "t", "expiresIn": 900}}
        )

    provider = build_service_token_provider(
        FilesSettings(auth_api_base_url="http://auth/api/v1", service_client_secret=SECRET),
        transport=httpx.MockTransport(handler),
    )

    assert provider is not None
    assert provider.token_for(USERS_AUDIENCE, "corr-1") == "t"
    [request] = seen
    assert request.url.path == "/api/v1/auth/service-tokens"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert json.loads(request.content) == {
        "serviceId": "arquivos",
        "serviceSecret": SECRET,
        "audience": "usuarios",
    }


def test_FalhasDaAuthApiTrazemOMotivo() -> None:
    def offline(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    def request_with(handler: Handler) -> ServiceTokenUnavailableError:
        request_token = build_service_token_requester(
            "http://auth/api/v1", 1.0, transport=httpx.MockTransport(handler)
        )
        with pytest.raises(ServiceTokenUnavailableError) as raised:
            request_token({"audience": "usuarios"}, None)
        return raised.value

    assert request_with(lambda r: httpx.Response(401, json={})).status_code == 401
    assert request_with(offline).error_type == "ConnectError"
    assert request_with(lambda r: httpx.Response(200, text="x")).error_type == "InvalidResponse"


def test_OTokenVaiEmAuthorizationEFicaGuardado() -> None:
    handler, seen = _recording()
    tokens = FakeTokens()
    client = _lookup(handler, tokens)

    client.names_by_id(["u"], "corr-1")
    client.names_by_id(["u"], "corr-2")

    assert [request.headers["Authorization"] for request in seen] == ["Bearer token-1"] * 2
    assert tokens.audiences == ["usuarios"]


def test_SemProvedorAChamadaSaiSemAuthorization() -> None:
    handler, seen = _recording()

    _lookup(handler, None).names_by_id(["u"], "corr-1")

    assert "Authorization" not in seen[0].headers


def test_TokenRecusadoSaiDoCache() -> None:
    handler, seen = _recording(status=401)
    client = _lookup(handler, FakeTokens())

    assert client.names_by_id(["u"], "corr-1") == {}
    client.names_by_id(["u"], "corr-2")

    assert [request.headers["Authorization"] for request in seen] == [
        "Bearer token-1",
        "Bearer token-2",
    ]


def test_FalhaNaAuthApiDevolveSemNomesSemChamarUsuarios() -> None:
    handler, seen = _recording()
    tokens = FakeTokens()
    tokens.error = ServiceTokenUnavailableError(status_code=401)
    capture = Capture()
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = _lookup(handler, tokens, capture, breaker)

    assert client.names_by_id(["u"], "corr-1") == {}

    assert seen == []
    [record] = capture.records
    assert (record["reason"], record["statusCode"]) == (SERVICE_TOKEN_UNAVAILABLE, 401)
    assert record["correlationId"] == "corr-1"
    assert SECRET not in json.dumps(record)
    # A falha foi na Auth API: o circuito de Usuarios continua fechado.
    tokens.error = None
    assert client.names_by_id(["u"], "corr-2") == {"u": "Ana"}
