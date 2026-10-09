"""Log tecnico das falhas nas chamadas a Auth API e ao Servico de Usuarios."""

from __future__ import annotations

import base64
import io
import json
import logging
from collections.abc import Callable

import httpx
import pytest

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from org_api.infrastructure.clients import (
    AuthApiPermissionResolver,
    CircuitBreaker,
    UsersApiCollaboratorCounter,
    UsersApiLinkCountClient,
)
from org_api.infrastructure.clients.dependency_failure_log import (
    DEPENDENCY_LOGGER_NAME,
    DependencyFailureLog,
    build_dependency_failure_record,
)

Handler = Callable[[httpx.Request], httpx.Response]


class RecordingFailureLog(DependencyFailureLog):
    """Guarda os registros em vez de escrever na saida."""

    def __init__(self) -> None:
        super().__init__("teste", logger=logging.getLogger(f"{DEPENDENCY_LOGGER_NAME}.teste"))
        self.entries: list[dict[str, object]] = []

    def record(
        self,
        reason: str,
        correlation_id: str | None,
        status_code: int | None = None,
        error_type: str | None = None,
    ) -> None:
        self.entries.append(
            {
                "reason": reason,
                "correlationId": correlation_id,
                "statusCode": status_code,
                "errorType": error_type,
            }
        )


def _auth(
    handler: Handler,
    log: RecordingFailureLog,
    threshold: int = 3,
) -> AuthApiPermissionResolver:
    return AuthApiPermissionResolver(
        client=httpx.Client(base_url="http://auth/api/v1", transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30),
        failure_log=log,
    )


def _users(
    handler: Handler,
    log: RecordingFailureLog,
    threshold: int = 3,
) -> UsersApiCollaboratorCounter:
    return UsersApiLinkCountClient(
        client=httpx.Client(base_url="http://users/api/v1", transport=httpx.MockTransport(handler)),
        circuit_breaker=CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=30),
        failure_log=log,
    ).for_request("token-secreto", "corr-1")


def _queda(request: httpx.Request) -> httpx.Response:
    raise httpx.ReadTimeout("lento", request=request)


def test_RegistroTrazDependenciaMotivoECorrelacaoSemCamposVazios() -> None:
    record = build_dependency_failure_record(
        env="local",
        dependency="users-api",
        reason="http_status",
        correlation_id="corr-1",
        status_code=403,
    )

    assert {key: record[key] for key in record if key != "timestamp"} == {
        "level": "WARNING",
        "service": "org-api",
        "env": "local",
        "message": "Falha na chamada a dependencia",
        "eventType": "dependency_failure",
        "dependency": "users-api",
        "reason": "http_status",
        "statusCode": 403,
        "correlationId": "corr-1",
    }


def test_RecordEscreveUmaLinhaJsonSemOToken() -> None:
    stream = io.StringIO()
    logger = logging.getLogger(f"{DEPENDENCY_LOGGER_NAME}.saida")
    logger.handlers = [logging.StreamHandler(stream)]
    logger.propagate = False

    DependencyFailureLog("auth-api", env="test", logger=logger).record(
        "network_error", "corr-9", error_type="ConnectError"
    )

    [line] = stream.getvalue().splitlines()
    assert json.loads(line)["dependency"] == "auth-api"
    assert "token" not in line.lower()


def _jwt(sub: str | None) -> str:
    def encode(value: dict[str, str]) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    claims = {"sub": sub} if sub is not None else {}
    return f"{encode({'alg': 'RS256'})}.{encode(claims)}.assinatura"


def _permissoes_ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(
        200, json={"success": True, "data": {"permissions": [{"code": "structures.properties.read"}]}}
    )


@pytest.mark.parametrize("token", ["token-que-nao-e-jwt", _jwt(None)])
def test_AuthRegistraQuandoOTokenNaoTemSubEMantemAOperacao(token: str) -> None:
    log = RecordingFailureLog()

    principal = _auth(_permissoes_ok, log).resolve(token, correlation_id="corr-7")

    assert principal.user_id is None
    assert principal.has_unrestricted("structures.properties.read")
    assert log.entries == [
        {
            "reason": "missing_subject",
            "correlationId": "corr-7",
            "statusCode": None,
            "errorType": None,
        }
    ]


def test_AuthNaoRegistraQuandoOTokenTemSub() -> None:
    log = RecordingFailureLog()

    principal = _auth(_permissoes_ok, log).resolve(_jwt("user-42"), correlation_id="corr-7")

    assert principal.user_id == "user-42"
    assert log.entries == []


def test_AuthRegistraFalhaDeRedeEDepoisCircuitoAberto() -> None:
    log = RecordingFailureLog()
    resolver = _auth(_queda, log, threshold=1)

    for _ in range(2):
        with pytest.raises(PermissionResolutionUnavailableError):
            resolver.resolve("token", correlation_id="corr-1")

    assert [(e["reason"], e["errorType"]) for e in log.entries] == [
        ("network_error", "ReadTimeout"),
        ("circuit_open", None),
    ]


def test_AuthRegistraStatusInesperadoERespostaForaDoContrato() -> None:
    log = RecordingFailureLog()

    with pytest.raises(PermissionResolutionUnavailableError):
        _auth(lambda r: httpx.Response(400, json={}), log).resolve("token", "corr-1")
    with pytest.raises(PermissionResolutionUnavailableError):
        _auth(lambda r: httpx.Response(200, json={"data": {}}), log).resolve("token", "corr-1")

    assert [(e["reason"], e["statusCode"]) for e in log.entries] == [
        ("http_status", 400),
        ("invalid_response", None),
    ]


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [(401, AccessTokenRejectedError), (403, PasswordChangeRequiredError)],
)
def test_AuthNaoRegistraRecusaDoTokenNemTrocaDeSenha(
    status_code: int,
    expected: type[Exception],
) -> None:
    log = RecordingFailureLog()

    with pytest.raises(expected):
        _auth(lambda r: httpx.Response(status_code, json={}), log).resolve("token", "corr-1")

    assert log.entries == []


def test_UsuariosRegistraPermissaoNegadaComOStatus() -> None:
    log = RecordingFailureLog()

    with pytest.raises(CollaboratorCountUnavailableError):
        _users(lambda r: httpx.Response(403, json={}), log).count_active_collaborators(["p-1"])

    assert log.entries == [
        {"reason": "http_status", "correlationId": "corr-1", "statusCode": 403, "errorType": None}
    ]


def test_UsuariosRegistraFalhaDeRedeRespostaInvalidaECircuitoAberto() -> None:
    log = RecordingFailureLog()
    counter = _users(_queda, log, threshold=1)

    with pytest.raises(CollaboratorCountUnavailableError):
        counter.count_active_collaborators(["p-1"])
    with pytest.raises(CollaboratorCountUnavailableError):
        counter.count_active_collaborators(["p-1"])
    with pytest.raises(CollaboratorCountUnavailableError):
        _users(
            lambda r: httpx.Response(200, json={"data": {"items": []}}), log
        ).count_active_collaborators(["p-1"])

    assert [e["reason"] for e in log.entries] == [
        "network_error",
        "circuit_open",
        "invalid_response",
    ]


def test_SucessoNaoRegistraNada() -> None:
    log = RecordingFailureLog()

    def ok(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": {"items": [{"propertyId": "p-1", "collaboratorsCount": 2}]}},
        )

    assert _users(ok, log).count_active_collaborators(["p-1"]) == {"p-1": 2}
    assert log.entries == []
