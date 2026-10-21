"""Resolucao de permissoes pela Auth API (ADR-007, HLD 5.4).

A Auth API e simulada por httpx.MockTransport: `getCurrentUserPermissions` ainda nao
esta implementada (TASK-AUTH-018).
"""

from __future__ import annotations

import base64
import json
import logging

import httpx
import pytest

from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.permissions import GrantedPermission, Principal
from users_api.infrastructure.clients.auth_api_permission_resolver import (
    AuthApiPermissionResolver,
)
from users_api.infrastructure.clients.circuit_breaker import CircuitBreaker

BASE_URL = "http://auth.local/api/v1"
TOKEN = "token-de-teste"
PERMISSIONS_BODY = {
    "success": True,
    "data": {
        "permissions": [
            {"code": "users.links.read"},
            {"code": "users.users.read", "scope": "property"},
        ]
    },
}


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


def _resolver(recorder: Recorder, *, failure_threshold: int = 5, clock=None, logger=None):
    return AuthApiPermissionResolver(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(recorder)),
        circuit_breaker=CircuitBreaker(
            failure_threshold=failure_threshold,
            reset_timeout_seconds=30,
            **({"clock": clock} if clock else {}),
        ),
        logger=logger,
    )


def _ok() -> httpx.Response:
    return httpx.Response(200, json=PERMISSIONS_BODY)


def test_DevolveAsPermissoesERepassaTokenECorrelacao() -> None:
    recorder = Recorder(_ok())

    principal = _resolver(recorder).resolve(TOKEN, "corr-1")

    assert principal == Principal(
        permissions=(
            GrantedPermission("users.links.read"),
            GrantedPermission("users.users.read", "property"),
        )
    )
    request = recorder.requests[0]
    assert request.url.path == "/api/v1/auth/me/permissions"
    assert request.headers["Authorization"] == f"Bearer {TOKEN}"
    assert request.headers["X-Correlation-ID"] == "corr-1"


def _jwt(claims: dict) -> str:
    def part(value: dict) -> str:
        raw = base64.urlsafe_b64encode(json.dumps(value).encode()).decode()
        return raw.rstrip("=")

    return f"{part({'alg': 'HS256'})}.{part(claims)}.assinatura"


def test_UsuarioDoPrincipalVemDoSubDoToken() -> None:
    principal = _resolver(Recorder(_ok())).resolve(_jwt({"sub": "user-9"}), None)

    assert principal.user_id == "user-9"


@pytest.mark.parametrize("token", [TOKEN, _jwt({"sub": 9}), "a.%%%.c"])
def test_TokenSemSubLegivelDeixaOUsuarioNulo(token: str) -> None:
    assert _resolver(Recorder(_ok())).resolve(token, None).user_id is None


def _error_body(code: str) -> dict:
    return {"success": False, "error": {"code": code, "message": "x"}}


@pytest.mark.parametrize(
    ("refusal", "error"),
    [
        (httpx.Response(401), AccessTokenRejectedError),
        (
            httpx.Response(403, json=_error_body("AUTH_PASSWORD_CHANGE_REQUIRED")),
            PasswordChangeRequiredError,
        ),
        # Outro 403: a Auth respondeu, mas nao e senha temporaria.
        (httpx.Response(403, json=_error_body("FORBIDDEN")), PermissionResolutionUnavailableError),
        (httpx.Response(403), PermissionResolutionUnavailableError),
    ],
)
def test_RecusaDaAuthApiNaoContaComoFalha(refusal: httpx.Response, error: type[Exception]) -> None:
    recorder = Recorder(refusal, _ok())
    resolver = _resolver(recorder, failure_threshold=1)

    with pytest.raises(error):
        resolver.resolve(TOKEN, None)

    assert resolver.resolve(TOKEN, None).has_unrestricted("users.links.read")


def test_QuedaDeConexaoERepetidaUmaVez() -> None:
    recorder = Recorder(httpx.ConnectError("caiu"), _ok())

    assert _resolver(recorder).resolve(TOKEN, None).has_unrestricted("users.links.read")
    assert len(recorder.requests) == 2


@pytest.mark.parametrize(
    "step",
    [httpx.Response(503), httpx.Response(200, json={"success": True, "data": {}})],
)
def test_Erro5xxOuRespostaForaDoFormatoEIndisponibilidade(step: httpx.Response) -> None:
    with pytest.raises(PermissionResolutionUnavailableError):
        _resolver(Recorder(step)).resolve(TOKEN, None)


def test_CircuitoAbertoNaoChamaAAuthApi() -> None:
    recorder = Recorder(httpx.Response(500))
    resolver = _resolver(recorder, failure_threshold=1)

    for _ in range(2):
        with pytest.raises(PermissionResolutionUnavailableError):
            resolver.resolve(TOKEN, None)

    # A primeira chamada repetiu o 5xx uma vez; a segunda nem saiu.
    assert len(recorder.requests) == 2


def test_OutroErroDoHttpxNaChamadaDeTesteNaoTravaOCircuito() -> None:
    agora = [0.0]
    recorder = Recorder(
        httpx.Response(500), httpx.Response(500), httpx.DecodingError("gzip"), _ok()
    )
    resolver = _resolver(recorder, failure_threshold=1, clock=lambda: agora[0])

    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(TOKEN, None)

    agora[0] = 31.0
    with pytest.raises(PermissionResolutionUnavailableError):
        resolver.resolve(TOKEN, None)

    agora[0] = 62.0
    assert resolver.resolve(TOKEN, None).has_unrestricted("users.links.read")


def test_LogDaFalhaTemACorrelacaoENaoTemOToken(caplog: pytest.LogCaptureFixture) -> None:
    logger = logging.getLogger("teste.users_api.dependencies")
    caplog.set_level(logging.WARNING, logger=logger.name)

    with pytest.raises(PermissionResolutionUnavailableError):
        _resolver(Recorder(httpx.ConnectError("caiu")), logger=logger).resolve(TOKEN, "corr-9")

    record = json.loads(caplog.messages[-1])
    assert record["correlationId"] == "corr-9"
    assert record["dependency"] == "auth-api"
    assert record["reason"] == "network_error"
    assert TOKEN not in caplog.text
