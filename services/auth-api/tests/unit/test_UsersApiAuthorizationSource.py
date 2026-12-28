"""`getUserAuthorization` no cliente do Servico de Usuarios (TASK-AUTH-018, HLD 5.4).

O Servico de Usuarios e simulado por httpx.MockTransport.
"""

from __future__ import annotations

from collections.abc import Callable

import httpx
import pytest

from auth_api.application.ports.authorization import (
    AuthorizationSourceUnavailableError,
    Permission,
    UserAuthorization,
    UserNotAuthorizableError,
)
from auth_api.infrastructure.clients import (
    CircuitBreaker,
    UsersApiUserDirectory,
    build_users_api_user_directory,
)
from auth_api.settings import AuthSettings

BASE_URL = "http://usuarios.local/api/v1"
USER_ID = "user-10"

Handler = Callable[[httpx.Request], httpx.Response]


def _body(**data_overrides: object) -> dict[str, object]:
    data: dict[str, object] = {
        "userId": USER_ID,
        "roles": ["gerente-de-hotel", "auditoria"],
        "permissions": [
            {"code": "auth.audit.read"},
            {"code": "users.users.read", "scope": "property"},
        ],
    }
    data.update(data_overrides)

    return {"success": True, "data": data}


def _error(status_code: int, code: str) -> httpx.Response:
    return httpx.Response(status_code, json={"success": False, "error": {"code": code, "message": "x"}})


class Recorder:
    """Responde em sequencia e guarda cada requisicao recebida."""

    def __init__(self, *steps: httpx.Response | Exception) -> None:
        self.steps = list(steps)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]

        if isinstance(step, Exception):
            raise step

        return step


def _client(handler: Handler, *, failure_threshold: int = 5) -> UsersApiUserDirectory:
    return UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=failure_threshold, reset_timeout_seconds=30),
        max_retries=1,
    )


def test_DevolvePerfisEPermissoesComEscopo() -> None:
    recorder = Recorder(httpx.Response(200, json=_body()))

    authorization = _client(recorder).get_authorization(
        USER_ID,
        correlation_id="corr-1",
        access_token="token-do-usuario",
    )

    assert authorization == UserAuthorization(
        user_id=USER_ID,
        roles=("gerente-de-hotel", "auditoria"),
        permissions=(
            Permission(code="auth.audit.read"),
            Permission(code="users.users.read", scope="property"),
        ),
    )
    request = recorder.requests[0]
    assert request.method == "GET"
    assert request.url.path == "/api/v1/users/user-10/authorization"
    assert request.headers["X-Correlation-ID"] == "corr-1"
    assert request.headers["Authorization"] == "Bearer token-do-usuario"


def test_IdentificadorEhCodificadoNoCaminho() -> None:
    recorder = Recorder(httpx.Response(200, json=_body(userId="user/1")))

    _client(recorder).get_authorization("user/1")

    assert recorder.requests[0].url.raw_path == b"/api/v1/users/user%2F1/authorization"


@pytest.mark.parametrize(
    ("status_code", "code"),
    [(404, "USER_NOT_FOUND"), (409, "USER_INVALID_STATE")],
)
def test_UsuarioInexistenteOuSemAcessoNaoEhIndisponibilidade(status_code: int, code: str) -> None:
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30)
    client = UsersApiUserDirectory(
        client=httpx.Client(
            base_url=BASE_URL,
            transport=httpx.MockTransport(Recorder(_error(status_code, code))),
        ),
        circuit_breaker=breaker,
    )

    with pytest.raises(UserNotAuthorizableError):
        client.get_authorization(USER_ID)

    assert breaker.is_open is False


def test_Outro404EhFalhaDeConfiguracao() -> None:
    with pytest.raises(AuthorizationSourceUnavailableError):
        _client(Recorder(httpx.Response(404, text="nao encontrado"))).get_authorization(USER_ID)


@pytest.mark.parametrize(
    "body",
    [
        _body(userId="outro-usuario"),
        _body(roles=[]),
        _body(permissions=[{"code": "users.users.read", "scope": "region"}]),
        _body(permissions=["users.users.read"]),
        {"success": True},
    ],
    ids=["outro-usuario", "sem-perfis", "scope-fora-do-adr-007", "permissao-sem-objeto", "sem-data"],
)
def test_RespostaForaDoContratoEhIndisponibilidade(body: object) -> None:
    with pytest.raises(AuthorizationSourceUnavailableError):
        _client(Recorder(httpx.Response(200, json=body))).get_authorization(USER_ID)


def test_Erro5xxEhRepetidoUmaVez() -> None:
    recorder = Recorder(httpx.Response(503), httpx.Response(200, json=_body()))

    authorization = _client(recorder).get_authorization(USER_ID)

    assert authorization.user_id == USER_ID
    assert len(recorder.requests) == 2


def test_TimeoutNaoEhRepetidoEVaiParaIndisponibilidade() -> None:
    recorder = Recorder(httpx.ReadTimeout("lento"))

    with pytest.raises(AuthorizationSourceUnavailableError):
        _client(recorder).get_authorization(USER_ID)

    assert len(recorder.requests) == 1


def test_CircuitoAbreDepoisDeFalhasSeguidasESemNovaChamada() -> None:
    recorder = Recorder(httpx.ConnectError("caiu"))
    client = _client(recorder, failure_threshold=2)

    for _ in range(2):
        with pytest.raises(AuthorizationSourceUnavailableError):
            client.get_authorization(USER_ID)

    chamadas = len(recorder.requests)

    with pytest.raises(AuthorizationSourceUnavailableError):
        client.get_authorization(USER_ID)

    assert len(recorder.requests) == chamadas


def test_ClienteMontadoTemTimeoutConfigurado() -> None:
    directory = build_users_api_user_directory(AuthSettings(users_api_timeout_seconds=1.5))

    assert directory._client.timeout.read == 1.5


# --- Token de servico da propria Auth API (ADR-031; DEC-118 q1; TASK-USER-034) ----------


class Tokens:
    """Token de servico assinado pela propria Auth API (DEC-118 q1), simulado."""

    def __init__(self, falha: Exception | None = None) -> None:
        self.versao = 1
        self.invalidados: list[str] = []
        self.pedidos: list[tuple[str, str | None]] = []
        self.falha = falha

    def token_for(self, audience: str, correlation_id: str | None = None) -> str:
        if self.falha is not None:
            raise self.falha
        self.pedidos.append((audience, correlation_id))
        return f"servico-{audience}-{self.versao}"

    def invalidate(self, audience: str) -> None:
        self.invalidados.append(audience)
        self.versao += 1


def test_AutorizacaoLevaOTokenDeServicoENaoODoUsuario() -> None:
    recorder = Recorder(httpx.Response(200, json=_body()))
    source = UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(recorder)),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        service_tokens=Tokens(),
    )

    source.get_authorization(USER_ID, correlation_id="corr-1", access_token="token-do-usuario")

    headers = recorder.requests[0].headers
    assert headers["Authorization"] == "Bearer servico-usuarios-1"
    # A rota nao usa o token do usuario (contrato de Usuarios): ele nao sai da Auth API.
    assert all("token-do-usuario" not in value for value in headers.values())


def test_SemOTokenDeServicoAAutorizacaoFicaIndisponivel() -> None:
    from sura_common.service_auth import ServiceTokenUnavailableError

    recorder = Recorder(httpx.Response(200, json=_body()))
    source = UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(recorder)),
        circuit_breaker=CircuitBreaker(failure_threshold=5, reset_timeout_seconds=30),
        max_retries=1,
        service_tokens=Tokens(falha=ServiceTokenUnavailableError(error_type="RuntimeError")),
    )

    with pytest.raises(AuthorizationSourceUnavailableError):
        source.get_authorization(USER_ID)

    assert recorder.requests == []
