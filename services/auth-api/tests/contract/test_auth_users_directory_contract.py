"""Login, renovacao e redefinicao consultando o Servico de Usuarios (TASK-AUTH-030, ADR-025).

O Servico de Usuarios fica em memoria; a credencial local guarda so hash e papeis.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryCredentialRepository,
    InMemoryPasswordResetRequestRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings

USER_ID = "user-1"
EMAIL = "adriana.almeida@exemplo.com"
PASSWORD = "Admin@123456"


@dataclass
class SpyEmailSender:
    sent: list[str] = field(default_factory=list)

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        del email, expires_at
        self.sent.append(code)


@dataclass
class Harness:
    client: TestClient
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    sender: SpyEmailSender

    def set_status(self, status: str) -> None:
        self.directory.put(UserIdentity(USER_ID, EMAIL, status))

    def login(self):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": PASSWORD, "deviceIdentifier": "dispositivo-teste"},
        )

    def refresh(self, refresh_token: str):
        return self.client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings()
    password_service = PasswordService()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")])
    credentials = InMemoryCredentialRepository(
        [UserCredential(USER_ID, password_service.hash_password(PASSWORD), ("admin",))]
    )
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = SpyEmailSender()
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        password_reset_email_sender=sender,
    )
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()

    try:
        yield Harness(TestClient(app), directory, credentials, sender)
    finally:
        app.dependency_overrides.clear()


def _assert_service_unavailable(response) -> None:
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "accessToken" not in response.text
    assert "refreshToken" not in response.text


@pytest.mark.parametrize("status", ["active", "invited", "registration_pending"])
def test_LoginDeSituacaoQueIniciaSessaoEmiteTokens(harness: Harness, status: str) -> None:
    harness.set_status(status)

    response = harness.login()

    assert response.status_code == 200
    data = response.json()["data"]
    # Sem resolvedor de perfis, os papeis da credencial local vao para o token (ver TASK-AUTH-018).
    assert data["user"] == {"id": USER_ID, "email": EMAIL, "roles": ["admin"]}
    me = harness.client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {data['accessToken']}"})
    assert me.json()["data"]["user"] == data["user"]


@pytest.mark.parametrize(
    "status", ["invitation_expired", "invitation_cancelled", "inactive", "blocked", "desconhecida"]
)
def test_LoginDeSituacaoQueImpedeAutenticacaoRetorna401(harness: Harness, status: str) -> None:
    harness.set_status(status)

    response = harness.login()

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_LoginSemCredencialNaAuthApiRetorna401(harness: Harness) -> None:
    harness.directory.put(UserIdentity("user-sem-credencial", "outra@exemplo.com", "active"))

    response = harness.client.post(
        "/api/v1/auth/login",
        json={"email": "outra@exemplo.com", "password": PASSWORD, "deviceIdentifier": "d-1"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_RenovacaoDeUsuarioInativadoDepoisDoLoginRetorna401(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    harness.set_status("inactive")

    response = harness.refresh(refresh_token)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_DuasRenovacoesSeguidasGeramDuasConsultas(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    calls_after_login = harness.directory.calls

    first = harness.refresh(refresh_token)
    second = harness.refresh(first.json()["data"]["refreshToken"])

    assert (first.status_code, second.status_code) == (200, 200)
    assert harness.directory.calls - calls_after_login == 2


def test_ServicoDeUsuariosIndisponivelNoLoginENaRenovacaoRetorna503(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    harness.directory.available = False

    _assert_service_unavailable(harness.login())
    _assert_service_unavailable(harness.refresh(refresh_token))

    # O refresh token nao foi consumido: volta a valer quando o servico responde.
    harness.directory.available = True
    assert harness.refresh(refresh_token).status_code == 200


def test_ServicoDeUsuariosIndisponivelNaSolicitacaoDeRedefinicaoNaoEnviaCodigo(
    harness: Harness,
) -> None:
    harness.directory.available = False

    response = harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL})

    _assert_service_unavailable(response)
    assert harness.sender.sent == []


def test_ServicoDeUsuariosIndisponivelNaConfirmacaoNaoTrocaASenha(harness: Harness) -> None:
    assert harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL}).status_code == 200
    [code] = harness.sender.sent
    verified = harness.client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": EMAIL, "code": code},
    )
    assert verified.status_code == 200
    reset_token = verified.json()["data"]["resetToken"]
    hash_before = harness.credentials.get_by_id(USER_ID).password_hash
    harness.directory.available = False

    response = harness.client.post(
        "/api/v1/auth/password/reset",
        json={"resetToken": reset_token, "newPassword": "NovaSenha@123456"},
    )

    _assert_service_unavailable(response)
    assert harness.credentials.get_by_id(USER_ID).password_hash == hash_before


def test_ServicoDeUsuariosIndisponivelNaValidacaoDoCodigoNaoConsomeTentativa(
    harness: Harness,
) -> None:
    # TASK-AUTH-027: sem o diretorio, `verifyPasswordCode` responde 503 sem tocar no codigo.
    assert harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL}).status_code == 200
    [code] = harness.sender.sent
    harness.directory.available = False

    response = harness.client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": EMAIL, "code": code},
    )

    _assert_service_unavailable(response)
    harness.directory.available = True
    verified = harness.client.post(
        "/api/v1/auth/password/verify-code",
        json={"email": EMAIL, "code": code},
    )
    assert verified.status_code == 200
