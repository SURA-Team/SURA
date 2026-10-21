"""Troca de senha no primeiro acesso e sessao restrita (TASK-AUTH-039, ADR-026, RN-AUTH-38).

Mesmo arranjo do teste da TASK-AUTH-037: o Servico de Usuarios fica em memoria, a senha
usa bcrypt de verdade e o e-mail vai para um espiao, que guarda a senha temporaria so para
o teste conseguir entrar com ela.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_context_allowing_restricted_session,
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
    get_rate_limiter,
    get_temporary_password_service,
)
from auth_api.api.routes import auth_router
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import Permission, UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.temporary_password_service import TemporaryPasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
    InMemoryPasswordResetTokenRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings

USER_ID = "user-3"
EMAIL = "carla.dias@exemplo.com"
START = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)
DEFINITIVE = "Definitiva#2026"
ME_PATH = "/api/v1/auth/me"
PERMISSIONS_PATH = "/api/v1/auth/me/permissions"
LOGOUT_PATH = "/api/v1/auth/logout"


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


class FakeAuthorizationSource:
    """Perfis e permissoes vindos do Servico de Usuarios; o convite copia os do cargo (ADR-030)."""

    def resolve(self, user_id: str) -> UserAuthorization:
        return self.get_authorization(user_id)

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        del correlation_id, access_token
        return UserAuthorization(
            user_id=user_id,
            roles=("recepcao",),
            permissions=(Permission(code="structures.properties.read"),),
        )


@dataclass
class SpyFirstAccessSender:
    sent: list[str] = field(default_factory=list)

    def send_first_access_email(self, *, email: str, temporary_password: str) -> None:
        del email
        self.sent.append(temporary_password)


@dataclass
class Harness:
    client: TestClient
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    temporary_passwords: InMemoryTemporaryPasswordRepository
    sessions: InMemorySessionRepository
    refresh_tokens: InMemoryRefreshTokenRepository
    sender: SpyFirstAccessSender
    audit: InMemoryAuditRepository
    clock: Clock
    service: TemporaryPasswordService

    def temporary_password(self) -> str:
        """Emite a senha temporaria do convite, como o Servico de Usuarios faz."""

        self.service.issue(USER_ID, idempotency_key=f"convite-{len(self.sender.sent) + 1}")
        return self.sender.sent[-1]

    def login(self, password: str, device: str = "celular-1"):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": password, "deviceIdentifier": device},
        )

    def restricted_login(self) -> dict:
        response = self.login(self.temporary_password())
        assert response.status_code == 200
        assert response.json()["data"]["passwordChangeRequired"] is True
        return response.json()["data"]


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings(sura_env="test")
    clock = Clock()
    password_service = PasswordService()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "invited")])
    credentials = InMemoryCredentialRepository()
    temporary_passwords = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = SpyFirstAccessSender()
    audit = InMemoryAuditRepository()
    source = FakeAuthorizationSource()
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_token_repository=InMemoryPasswordResetTokenRepository(),
        audit_repository=audit,
        clock=clock,
        roles_resolver=source,
        temporary_password_repository=temporary_passwords,
    )
    service = TemporaryPasswordService(
        directory=directory,
        repository=temporary_passwords,
        password_service=password_service,
        email_sender=sender,
        auth_service=auth_service,
        audit_repository=audit,
        clock=clock,
    )
    authorization_service = AuthorizationService(source, InMemoryAuthorizationCache())
    rate_limiter = InMemoryRateLimiter()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter
    app.dependency_overrides[get_temporary_password_service] = lambda: service
    app.dependency_overrides[get_authorization_service] = lambda: authorization_service

    try:
        yield Harness(
            TestClient(app),
            directory,
            credentials,
            temporary_passwords,
            sessions,
            refresh_tokens,
            sender,
            audit,
            clock,
            service,
        )
    finally:
        app.dependency_overrides.clear()


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _error_code(response) -> str:
    return response.json()["error"]["code"]


# --------------------------------------------------------------------------------------
# Sessao restrita (RN-AUTH-38)
# --------------------------------------------------------------------------------------


def test_SessaoRestritaNegaPermissoesMasAceitaMeELogout(harness: Harness) -> None:
    # Criterio 10.
    headers = _bearer(harness.restricted_login()["accessToken"])

    permissions = harness.client.get(PERMISSIONS_PATH, headers=headers)
    me = harness.client.get(ME_PATH, headers=headers)
    logout = harness.client.post(LOGOUT_PATH, headers=headers)

    assert permissions.status_code == 403
    assert permissions.json() == {
        "success": False,
        "error": {
            "code": "AUTH_PASSWORD_CHANGE_REQUIRED",
            "message": "Troque sua senha para continuar.",
            # Sem `requiredPermission`: excecao do ADR-026 ao ADR-019.
            "details": {},
        },
    }
    assert me.status_code == 200
    assert me.json()["data"]["user"]["id"] == USER_ID
    assert logout.status_code == 200


def test_SessaoComumContinuaComPermissoes(harness: Harness) -> None:
    harness.credentials.save(UserCredential(USER_ID, PasswordService().hash_password(DEFINITIVE)))

    login = harness.login(DEFINITIVE).json()["data"]
    response = harness.client.get(PERMISSIONS_PATH, headers=_bearer(login["accessToken"]))

    assert login["passwordChangeRequired"] is False
    assert response.status_code == 200


def test_SemTokenAsRotasLiberadasContinuamCom401(harness: Harness) -> None:
    for method, path in (("GET", ME_PATH), ("POST", LOGOUT_PATH), ("GET", PERMISSIONS_PATH)):
        response = harness.client.request(method, path)

        assert response.status_code == 401
        assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"


# Rotas que aceitam a sessao restrita; toda outra rota protegida a nega por padrao.
ROTAS_LIBERADAS_A_SESSAO_RESTRITA = {"/auth/me", "/auth/logout"}


def test_SoAsRotasLiberadasAceitamASessaoRestrita() -> None:
    liberadas = {
        route.path
        for route in auth_router.routes
        if isinstance(route, APIRoute)
        and any(
            dependency.call is get_auth_context_allowing_restricted_session
            for dependency in route.dependant.dependencies
        )
    }

    assert liberadas == ROTAS_LIBERADAS_A_SESSAO_RESTRITA
