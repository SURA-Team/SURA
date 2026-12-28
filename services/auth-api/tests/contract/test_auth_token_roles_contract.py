"""Perfis do access token vindos de `getUserAuthorization` (TASK-AUTH-018, ADR-007, ADR-013).

A identidade e os perfis ficam em dois Servicos de Usuarios em memoria, para que cada um
possa cair sozinho. A credencial local guarda um perfil diferente, que nunca chega ao token.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import (
    AuthorizationCacheUnavailableError,
    CachedAuthorization,
    CacheStamp,
    Permission,
    UserAuthorization,
)
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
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
LOCAL_ROLES = ("admin",)
SERVICE_ROLES = ("gestor-de-propriedade",)


class SwitchableCache:
    """Cache em memoria que pode ficar indisponivel, como o Redis fora do ar."""

    def __init__(self) -> None:
        self._cache = InMemoryAuthorizationCache()
        self.available = True

    def read(self, user_id: str) -> CachedAuthorization:
        self._check()
        return self._cache.read(user_id)

    def write(self, user_id: str, stamp: CacheStamp, authorization: UserAuthorization) -> None:
        self._check()
        self._cache.write(user_id, stamp, authorization)

    def invalidate_users(self, user_ids: tuple[str, ...]) -> None:
        self._check()
        self._cache.invalidate_users(user_ids)

    def invalidate_all(self) -> None:
        self._check()
        self._cache.invalidate_all()

    def _check(self) -> None:
        if not self.available:
            raise AuthorizationCacheUnavailableError


@dataclass
class Harness:
    client: TestClient
    authorization_source: InMemoryUserDirectory
    authorization_service: AuthorizationService
    cache: SwitchableCache

    def login(self):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": PASSWORD, "deviceIdentifier": "dispositivo-teste"},
        )

    def refresh(self, refresh_token: str):
        return self.client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})

    def set_roles(self, roles: tuple[str, ...]) -> None:
        """Muda os perfis no Servico de Usuarios e pede a invalidacao, como ele faria."""

        self.authorization_source.put_authorization(_authorization(roles))
        self.authorization_service.invalidate_users((USER_ID,))


def _authorization(roles: tuple[str, ...]) -> UserAuthorization:
    return UserAuthorization(
        USER_ID,
        roles=roles,
        permissions=(Permission("structures.properties.read", "property"),),
    )


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings()
    password_service = PasswordService()
    identity_directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")])
    authorization_source = InMemoryUserDirectory(authorizations=[_authorization(SERVICE_ROLES)])
    cache = SwitchableCache()
    authorization_service = AuthorizationService(source=authorization_source, cache=cache)
    credentials = InMemoryCredentialRepository(
        [UserCredential(USER_ID, password_service.hash_password(PASSWORD), LOCAL_ROLES)]
    )
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    auth_service = AuthService(
        DirectoryUserRepository(identity_directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens),
        roles_resolver=authorization_service,
    )
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()

    try:
        yield Harness(TestClient(app), authorization_source, authorization_service, cache)
    finally:
        app.dependency_overrides.clear()


def _claims(access_token: str) -> dict[str, object]:
    payload = access_token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


def _assert_service_unavailable(response) -> None:
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "accessToken" not in response.text
    assert "refreshToken" not in response.text


def test_LoginEmiteRolesDoServicoDeUsuariosESemClaimDePermissao(harness: Harness) -> None:
    response = harness.login()

    assert response.status_code == 200
    claims = _claims(response.json()["data"]["accessToken"])
    assert claims["roles"] == list(SERVICE_ROLES)
    assert not any("permission" in key.lower() for key in claims)
    assert harness.authorization_source.authorization_calls == 1


def test_RenovacaoEmiteRolesAtuaisDepoisDaInvalidacao(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    harness.set_roles(("supervisor",))

    response = harness.refresh(refresh_token)

    assert response.status_code == 200
    claims = _claims(response.json()["data"]["accessToken"])
    assert claims["roles"] == ["supervisor"]
    assert not any("permission" in key.lower() for key in claims)


def test_RenovacaoSemInvalidacaoUsaOCacheDosPerfis(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]

    response = harness.refresh(refresh_token)

    assert response.status_code == 200
    assert _claims(response.json()["data"]["accessToken"])["roles"] == list(SERVICE_ROLES)
    assert harness.authorization_source.authorization_calls == 1


def test_LoginDeUsuarioEmUserInvalidStateRetorna401(harness: Harness) -> None:
    harness.authorization_source.remove_authorization(USER_ID)

    response = harness.login()

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_RenovacaoDeUsuarioEmUserInvalidStateRetorna401(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    harness.authorization_source.remove_authorization(USER_ID)
    harness.authorization_service.invalidate_users((USER_ID,))

    response = harness.refresh(refresh_token)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_REFRESH_FAILED"


def test_ServicoDeUsuariosIndisponivelParaPerfisRetorna503(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    harness.authorization_service.invalidate_users((USER_ID,))
    harness.authorization_source.available = False

    _assert_service_unavailable(harness.login())
    _assert_service_unavailable(harness.refresh(refresh_token))

    # O refresh token nao foi consumido: volta a valer quando o servico responde.
    harness.authorization_source.available = True
    assert harness.refresh(refresh_token).status_code == 200


def test_RedisIndisponivelNoLoginENaRenovacaoRetorna503(harness: Harness) -> None:
    refresh_token = harness.login().json()["data"]["refreshToken"]
    calls_before = harness.authorization_source.authorization_calls
    harness.cache.available = False

    _assert_service_unavailable(harness.login())
    _assert_service_unavailable(harness.refresh(refresh_token))
    # Sem o cache, o Servico de Usuarios nem e consultado: nada e concedido por omissao.
    assert harness.authorization_source.authorization_calls == calls_before

    harness.cache.available = True
    assert harness.refresh(refresh_token).status_code == 200
