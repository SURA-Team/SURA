"""`X-Correlation-ID` nas consultas da Auth API ao Servico de Usuarios (TASK-AUTH-038).

HLD geral 5.4 e 9, ADR-025 e ADR-007. O cliente HTTP e o real (`UsersApiUserDirectory`),
e o Servico de Usuarios e simulado no transporte (`httpx.MockTransport`): cada teste le o
cabecalho que chegou em `findUserIdentityByEmail`, `getUserIdentity` e
`getUserAuthorization`.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import timedelta
from typing import Any
from uuid import UUID

import httpx
import pytest
from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User, UserCredential
from auth_api.infrastructure.clients import CircuitBreaker, UsersApiUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
    build_session_refresh_unit,
)
from auth_api.main import app

BASE_URL = "http://usuarios.local/api/v1"
CLIENT_LOGGER = "auth_api.infrastructure.clients.users_api_user_directory"
FIND_BY_EMAIL = "findUserIdentityByEmail"
GET_IDENTITY = "getUserIdentity"
GET_AUTHORIZATION = "getUserAuthorization"


class FakeUsersService:
    """Servico de Usuarios simulado: guarda a operacao e o cabecalho de cada consulta."""

    def __init__(self, user: User) -> None:
        self.user = user
        self.calls: list[tuple[str, str | None]] = []
        self.down = False

    def __call__(self, request: httpx.Request) -> httpx.Response:
        operation = _operation(request)
        self.calls.append((operation, request.headers.get(CORRELATION_ID_HEADER)))

        if self.down:
            raise httpx.ReadTimeout("Servico de Usuarios sem resposta", request=request)

        if operation == GET_AUTHORIZATION:
            data = {"userId": self.user.user_id, "roles": list(self.user.roles), "permissions": []}
        else:
            data = {"id": self.user.user_id, "email": self.user.email, "status": "active"}

        return httpx.Response(200, json={"success": True, "data": data})

    def take(self) -> list[tuple[str, str | None]]:
        calls, self.calls = self.calls, []
        return calls


def _operation(request: httpx.Request) -> str:
    path = request.url.path

    if path == "/api/v1/users/identity":
        return FIND_BY_EMAIL

    if path.endswith("/authorization"):
        return GET_AUTHORIZATION

    return GET_IDENTITY


@dataclass
class CorrelationContext:
    Http: Any
    Users: FakeUsersService
    Cache: InMemoryAuthorizationCache


@pytest.fixture
def correlation(auth_http_context) -> CorrelationContext:
    """O `AuthService` do conftest, com o repositorio e a autorizacao do Servico de Usuarios."""

    ctx = auth_http_context
    settings = app.dependency_overrides[get_auth_settings]()
    users = FakeUsersService(ctx.User)
    directory = UsersApiUserDirectory(
        client=httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(users)),
        circuit_breaker=CircuitBreaker(failure_threshold=100, reset_timeout_seconds=30),
        max_retries=1,
    )
    credentials = InMemoryCredentialRepository(
        [UserCredential(user_id=ctx.User.user_id, password_hash="hashed-password", roles=ctx.User.roles)]
    )
    cache = InMemoryAuthorizationCache()
    authorization_service = AuthorizationService(directory, cache)
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        ctx.PasswordService,
        JwtTokenService(settings=settings, refresh_token_repository=ctx.RefreshTokenRepository),
        settings=settings,
        session_repository=ctx.SessionRepository,
        refresh_token_repository=ctx.RefreshTokenRepository,
        session_refresh_unit=build_session_refresh_unit(
            ctx.SessionRepository, ctx.RefreshTokenRepository, clock=ctx.Clock
        ),
        device_repository=ctx.DeviceRepository,
        password_reset_request_repository=ctx.PasswordResetRequestRepository,
        password_reset_email_sender=ctx.PasswordResetEmailSender,
        audit_repository=ctx.AuditRepository,
        roles_resolver=authorization_service,
        clock=ctx.Clock,
    )
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_authorization_service] = lambda: authorization_service

    return CorrelationContext(Http=ctx, Users=users, Cache=cache)


def _headers(correlation_id: str | None, access_token: str | None = None) -> dict[str, str]:
    headers = {CORRELATION_ID_HEADER: correlation_id} if correlation_id else {}

    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    return headers


def _login(c: CorrelationContext, correlation_id: str | None = None) -> httpx.Response:
    return c.Http.Client.post(
        "/api/v1/auth/login",
        json={"email": c.Http.User.email, "password": "senha-segura", "deviceIdentifier": "dispositivo-teste"},
        headers=_headers(correlation_id),
    )


def _refresh(c: CorrelationContext, refresh_token: str, correlation_id: str | None = None) -> httpx.Response:
    # Sem perfis em cache, como depois da validade do cache: a renovacao vai a getUserAuthorization.
    c.Cache.invalidate_all()

    return c.Http.Client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": refresh_token},
        headers=_headers(correlation_id),
    )


def _forgot(c: CorrelationContext, correlation_id: str | None = None) -> httpx.Response:
    return c.Http.Client.post(
        "/api/v1/auth/password/forgot",
        json={"email": c.Http.User.email},
        headers=_headers(correlation_id),
    )


def _reset(c: CorrelationContext, correlation_id: str | None = None) -> httpx.Response:
    # Um `_forgot` anterior no mesmo teste ainda estaria no intervalo de reenvio (TASK-AUTH-027).
    c.Http.Clock.CurrentTime += timedelta(seconds=60)
    c.Http.RateLimiter.clear()
    raw_token = c.Http.obtain_reset_token()
    c.Users.take()

    return c.Http.Client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": raw_token, "newPassword": "NovaSenha@123"},
        headers=_headers(correlation_id),
    )


def _me(c: CorrelationContext, access_token: str, correlation_id: str | None = None) -> httpx.Response:
    return c.Http.Client.get("/api/v1/auth/me", headers=_headers(correlation_id, access_token))


def _logged_in_tokens(c: CorrelationContext) -> dict[str, str]:
    response = _login(c)
    assert response.status_code == 200
    c.Users.take()

    return response.json()["data"]


def test_LoginLevaOMesmoValorAIdentidadeEAAutorizacao(correlation) -> None:
    response = _login(correlation, "corr-login")

    assert response.status_code == 200
    assert correlation.Users.take() == [(FIND_BY_EMAIL, "corr-login"), (GET_AUTHORIZATION, "corr-login")]


def test_RenovacaoLevaOMesmoValorAIdentidadeEAAutorizacao(correlation) -> None:
    tokens = _logged_in_tokens(correlation)

    response = _refresh(correlation, tokens["refreshToken"], "corr-refresh")

    assert response.status_code == 200
    assert correlation.Users.take() == [(GET_IDENTITY, "corr-refresh"), (GET_AUTHORIZATION, "corr-refresh")]


def test_RecuperacaoDeSenhaLevaOValorAConsultaPorEmail(correlation) -> None:
    response = _forgot(correlation, "corr-forgot")

    assert response.status_code == 200
    assert correlation.Users.take() == [(FIND_BY_EMAIL, "corr-forgot")]


def test_RedefinicaoDeSenhaLevaOValorAConsultaDaIdentidade(correlation) -> None:
    response = _reset(correlation, "corr-reset")

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert correlation.Users.take() == [(GET_IDENTITY, "corr-reset")]


def test_UsuarioAutenticadoLevaOValorAConsultaDaIdentidade(correlation) -> None:
    tokens = _logged_in_tokens(correlation)

    response = _me(correlation, tokens["accessToken"], "corr-me")

    assert response.status_code == 200
    assert correlation.Users.take() == [(GET_IDENTITY, "corr-me")]


def test_SemCabecalhoCadaRequisicaoGeraUmValorUsadoEmTodasAsConsultas(correlation) -> None:
    c = correlation

    login = _login(c)
    login_calls = c.Users.take()
    refresh = _refresh(c, login.json()["data"]["refreshToken"])
    refresh_calls = c.Users.take()
    forgot = _forgot(c)
    forgot_calls = c.Users.take()
    reset = _reset(c)
    reset_calls = c.Users.take()
    me = _me(c, _logged_in_tokens(c)["accessToken"])
    me_calls = c.Users.take()

    assert [r.status_code for r in (login, refresh, forgot, reset, me)] == [200] * 5
    assert [op for op, _ in login_calls] == [FIND_BY_EMAIL, GET_AUTHORIZATION]
    assert [op for op, _ in refresh_calls] == [GET_IDENTITY, GET_AUTHORIZATION]
    assert [op for op, _ in forgot_calls] == [FIND_BY_EMAIL]
    assert [op for op, _ in reset_calls] == [GET_IDENTITY]
    assert [op for op, _ in me_calls] == [GET_IDENTITY]

    generated = []
    for calls in (login_calls, refresh_calls, forgot_calls, reset_calls, me_calls):
        values = {value for _, value in calls}
        assert len(values) == 1
        (value,) = values
        assert value is not None
        UUID(value)
        generated.append(value)

    # Um valor por requisicao, e nao um fixo do processo.
    assert len(set(generated)) == 5


@pytest.mark.parametrize("sent", ["corr-falha-login", None], ids=["com-cabecalho", "sem-cabecalho"])
def test_FalhaNoLoginRegistraOValorEnviado(correlation, caplog, sent) -> None:
    correlation.Users.down = True

    with caplog.at_level(logging.WARNING, logger=CLIENT_LOGGER):
        response = _login(correlation, sent)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    _assert_failure_logged_with_sent_value(correlation, caplog, sent)


@pytest.mark.parametrize("sent", ["corr-falha-me", None], ids=["com-cabecalho", "sem-cabecalho"])
def test_FalhaNoUsuarioAutenticadoRegistraOValorEnviado(correlation, caplog, sent) -> None:
    access_token = _logged_in_tokens(correlation)["accessToken"]
    correlation.Users.down = True

    with caplog.at_level(logging.WARNING, logger=CLIENT_LOGGER):
        response = _me(correlation, access_token, sent)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    _assert_failure_logged_with_sent_value(correlation, caplog, sent)


def _assert_failure_logged_with_sent_value(c: CorrelationContext, caplog, sent: str | None) -> None:
    calls = c.Users.take()
    assert len(calls) == 1
    (_, received) = calls[0]
    assert received is not None
    if sent is not None:
        assert received == sent

    failures = [record for record in caplog.records if record.name == CLIENT_LOGGER]
    assert [record.event for record in failures] == ["timeout"]
    assert failures[0].correlation_id == received


def test_PermissoesContinuamRepassandoOValor(correlation) -> None:
    access_token = _logged_in_tokens(correlation)["accessToken"]
    correlation.Cache.invalidate_all()

    response = correlation.Http.Client.get(
        "/api/v1/auth/me/permissions",
        headers=_headers("corr-permissions", access_token),
    )

    assert response.status_code == 200
    assert correlation.Users.take() == [(GET_AUTHORIZATION, "corr-permissions")]


def test_ValorNaoEntraNaChaveDoCacheNemDoLimiteDeRequisicoes(correlation) -> None:
    _login(correlation, "corr-primeiro")
    second = _login(correlation, "corr-segundo")

    # O segundo login acha os perfis no cache mesmo com outro valor de correlacao.
    assert second.status_code == 200
    assert correlation.Users.take() == [
        (FIND_BY_EMAIL, "corr-primeiro"),
        (GET_AUTHORIZATION, "corr-primeiro"),
        (FIND_BY_EMAIL, "corr-segundo"),
    ]
    keys = list(correlation.Http.RateLimiter._hits_by_key)
    assert keys
    assert not any("corr-" in key for key in keys)
