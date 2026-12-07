"""Token de servico do Chat nas chamadas internas (ADR-031; SPEC-022, T086)."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

import httpx
import pytest
from sura_common.service_auth import ServiceTokenProvider, ServiceTokenUnavailableError

from chat_api.application.errors import DependencyUnavailableError
from chat_api.infrastructure.clients.circuit_breaker import CircuitBreaker
from chat_api.infrastructure.clients.dependency_failure_log import (
    SERVICE_TOKEN_UNAVAILABLE,
    DependencyFailureLog,
)
from chat_api.infrastructure.clients.files_api_read_url import FilesApiReadUrlClient
from chat_api.infrastructure.clients.internal_http import InternalHttpCaller
from chat_api.infrastructure.clients.service_token import (
    SERVICE_ID,
    USERS_AUDIENCE,
    build_service_token_provider,
    build_service_token_requester,
)
from chat_api.settings import ChatSettings, DependencySettings, load_chat_settings

Handler = Callable[[httpx.Request], httpx.Response]
SECRET = "segredo-do-chat-de-teste-com-mais-de-32-caracteres"
USER_TOKEN = "token-do-usuario"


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


def _provider(tokens: FakeTokens) -> ServiceTokenProvider:
    # Sem a espera depois de falha, testada no sura-common: aqui conta a chamada interna.
    return ServiceTokenProvider(
        service_id=SERVICE_ID,
        service_secret=SECRET,
        request_token=tokens,
        failure_backoff_seconds=0,
    )


def _caller(
    handler: Handler,
    service_tokens: ServiceTokenProvider | None,
    capture: Capture | None = None,
    circuit_breaker: CircuitBreaker | None = None,
) -> InternalHttpCaller:
    logger = logging.getLogger(f"tests.chat.service_token.{id(handler)}")
    logger.handlers = [capture or Capture()]
    logger.propagate = False
    return InternalHttpCaller(
        dependency="users-api",
        client=httpx.Client(base_url="http://users", transport=httpx.MockTransport(handler)),
        circuit_breaker=circuit_breaker
        or CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=0,
        failure_log=DependencyFailureLog("users-api", logger=logger),
        service_tokens=service_tokens,
        audience=USERS_AUDIENCE if service_tokens is not None else None,
    )


# Configuracao


def test_SegredoLidoDoAmbienteENaoApareceNoRepr() -> None:
    settings = load_chat_settings({"SERVICE_CLIENT_SECRET": f"  {SECRET}  "})

    assert settings.service_client_secret == SECRET
    assert SECRET not in repr(settings)


def test_SemSegredoNaoHaProvedor() -> None:
    assert build_service_token_provider(ChatSettings()) is None


def test_ComSegredoOProvedorPedeComOIdentificadorDoChat() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(
            200, json={"success": True, "data": {"serviceToken": "t", "expiresIn": 900}}
        )

    settings = ChatSettings(
        auth_api=DependencySettings("http://auth/api/v1"), service_client_secret=SECRET
    )
    provider = build_service_token_provider(settings, transport=httpx.MockTransport(handler))

    assert provider is not None
    assert provider.token_for(USERS_AUDIENCE, "corr-1") == "t"
    [request] = seen
    assert request.method == "POST"
    assert request.url.path == "/api/v1/auth/service-tokens"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert json.loads(request.content) == {
        "serviceId": "chat",
        "serviceSecret": SECRET,
        "audience": "usuarios",
    }


# Pedido a Auth API


def _requester(handler: Handler) -> Any:
    return build_service_token_requester(
        "http://auth/api/v1", 1.0, transport=httpx.MockTransport(handler)
    )


def test_RecusaDaAuthApiTrazOStatus() -> None:
    request_token = _requester(
        lambda request: httpx.Response(
            401, json={"success": False, "error": {"code": "AUTH_SERVICE_TOKEN_FAILED"}}
        )
    )

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        request_token({"audience": "usuarios"}, None)
    assert raised.value.status_code == 401


def test_FalhaDeRedeNaAuthApiTrazOTipo() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("fora do ar", request=request)

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        _requester(handler)({"audience": "usuarios"}, None)
    assert raised.value.error_type == "ConnectError"


def test_RespostaQueNaoEJsonViraRespostaInvalida() -> None:
    request_token = _requester(lambda request: httpx.Response(200, text="nao e json"))

    with pytest.raises(ServiceTokenUnavailableError) as raised:
        request_token({"audience": "usuarios"}, None)
    assert raised.value.error_type == "InvalidResponse"


# Envio nas chamadas internas


def test_ComProvedorOTokenDoDestinoVaiEmAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    tokens = FakeTokens()
    caller = _caller(handler, _provider(tokens))
    caller.get("users/directory", correlation_id="corr-1")
    caller.get("users/directory", correlation_id="corr-2")

    assert [request.headers["Authorization"] for request in seen] == ["Bearer token-1"] * 2
    assert tokens.audiences == ["usuarios"]


def test_SemProvedorAChamadaSaiSemAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    _caller(handler, None).get("users/directory", correlation_id="corr-1")

    assert "Authorization" not in seen[0].headers


def test_TokenRecusadoPeloDestinoSaiDoCache() -> None:
    statuses = iter([401, 200])
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(next(statuses), json={})

    tokens = FakeTokens()
    caller = _caller(handler, _provider(tokens))

    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-1")
    caller.get("users/directory", correlation_id="corr-2")

    assert [request.headers["Authorization"] for request in seen] == [
        "Bearer token-1",
        "Bearer token-2",
    ]


def test_FalhaNaAuthApiViraIndisponibilidadeSemChamarODestino() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={})

    tokens = FakeTokens()
    tokens.error = ServiceTokenUnavailableError(status_code=401)
    capture = Capture()
    circuit_breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    caller = _caller(handler, _provider(tokens), capture, circuit_breaker)

    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-1")

    assert seen == []
    [record] = capture.records
    assert record["reason"] == SERVICE_TOKEN_UNAVAILABLE
    assert record["statusCode"] == 401
    assert record["correlationId"] == "corr-1"
    assert SECRET not in json.dumps(record)
    # A falha foi na Auth API: o circuito do destino continua fechado.
    tokens.error = None
    caller.get("users/directory", correlation_id="corr-2")
    assert len(seen) == 1


def test_FalhaDoTokenNoTesteDoCircuitoNaoOTrava() -> None:
    # Circuito meio aberto e Auth API fora: a chamada de teste nao fica reservada (T086).
    statuses = iter([500, 200])
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(next(statuses), json={})

    now = [0.0]
    circuit_breaker = CircuitBreaker(
        failure_threshold=1, reset_timeout_seconds=30, clock=lambda: now[0]
    )
    tokens = FakeTokens()
    provider = _provider(tokens)
    caller = _caller(handler, provider, circuit_breaker=circuit_breaker)

    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-1")  # 500: abre o circuito
    now[0] = 31  # meio aberto
    provider.invalidate(USERS_AUDIENCE)  # o token venceu
    tokens.error = ServiceTokenUnavailableError(error_type="ConnectTimeout")
    with pytest.raises(DependencyUnavailableError):
        caller.get("users/directory", correlation_id="corr-2")
    tokens.error = None
    caller.get("users/directory", correlation_id="corr-3")

    assert len(seen) == 2


@pytest.mark.parametrize("env", ["development", "production", "staging"])
def test_ForaDeLocalETestOSegredoEObrigatorio(env: str) -> None:
    with pytest.raises(ValueError, match="SERVICE_CLIENT_SECRET"):
        load_chat_settings({"SURA_ENV": env})

    settings = load_chat_settings({"SURA_ENV": env, "SERVICE_CLIENT_SECRET": SECRET})
    assert settings.service_client_secret == SECRET


@pytest.mark.parametrize("env", ["local", "test", "LOCAL"])
def test_EmLocalETestOSegredoEOpcional(env: str) -> None:
    assert load_chat_settings({"SURA_ENV": env}).service_client_secret == ""


def test_ProvedorSemDestinoERecusado() -> None:
    with pytest.raises(ValueError):
        InternalHttpCaller(
            dependency="users-api",
            client=httpx.Client(base_url="http://users"),
            circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
            service_tokens=_provider(FakeTokens()),
        )


# Token do usuario no files-api


def _read_url_response(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"success": True, "data": {"url": "https://s3/foto"}})


def test_ComTokenDeServicoOTokenDoUsuarioVaiEmXForwardedAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _read_url_response(request)

    caller = _caller(handler, _provider(FakeTokens()))
    url = FilesApiReadUrlClient(caller).issue_read_url("file-1", USER_TOKEN, "corr-1")

    assert url == "https://s3/foto"
    assert seen[0].headers["Authorization"] == "Bearer token-1"
    assert seen[0].headers["X-Forwarded-Authorization"] == f"Bearer {USER_TOKEN}"


def test_SemTokenDeServicoOTokenDoUsuarioVaiEmAuthorization() -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _read_url_response(request)

    FilesApiReadUrlClient(_caller(handler, None)).issue_read_url("file-1", USER_TOKEN, "corr-1")

    assert seen[0].headers["Authorization"] == f"Bearer {USER_TOKEN}"
    assert "X-Forwarded-Authorization" not in seen[0].headers
