"""Criterios de aceite da TASK-AUTH-026: o mesmo objeto `User` no login e em /auth/me.

Fontes: ADR-013 (objeto `User`, raiz `/auth/me` e `roles` em lista aberta), ADR-007
(perfis no Servico de Usuarios), ADR-025 (e-mail por consulta sincrona, sem cache),
`RN-AUTH-12` (perfil obrigatorio) e o esquema `User` do contrato OpenAPI de Autenticacao e
Acessos do docs-sura (`id`, `email` e `roles`, com `minItems: 1`).

A identidade e os perfis ficam em dois Servicos de Usuarios em memoria, para que cada um
possa mudar ou cair sozinho.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import Permission, UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User, UserCredential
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
SERVICE_ROLES = ("admin", "gestor-de-propriedade")
USER_FIELDS = {"id", "email", "roles"}


@dataclass
class Harness:
    client: TestClient
    identity_directory: InMemoryUserDirectory
    authorization_source: InMemoryUserDirectory
    authorization_service: AuthorizationService
    token_service: JwtTokenService

    def login(self):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": PASSWORD, "deviceIdentifier": "dispositivo-teste"},
        )

    def login_data(self) -> dict:
        response = self.login()
        assert response.status_code == 200
        return response.json()["data"]

    def me(self, access_token: str):
        return self.client.get("/api/v1/auth/me", headers=_bearer(access_token))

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


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _claims(access_token: str) -> dict[str, object]:
    payload = access_token.split(".")[1]
    return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings()
    password_service = PasswordService()
    identity_directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")])
    authorization_source = InMemoryUserDirectory(authorizations=[_authorization(SERVICE_ROLES)])
    authorization_service = AuthorizationService(
        source=authorization_source,
        cache=InMemoryAuthorizationCache(),
    )
    credentials = InMemoryCredentialRepository(
        [UserCredential(USER_ID, password_service.hash_password(PASSWORD), ("credencial-local",))]
    )
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens)
    auth_service = AuthService(
        DirectoryUserRepository(identity_directory, credentials),
        password_service,
        token_service,
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens),
        roles_resolver=authorization_service,
    )
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_authorization_service] = lambda: authorization_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()

    try:
        yield Harness(
            TestClient(app),
            identity_directory,
            authorization_source,
            authorization_service,
            token_service,
        )
    finally:
        app.dependency_overrides.clear()


# Criterio 1: login e /auth/me devolvem exatamente os mesmos campos.


def test_LoginEMeDevolvemOMesmoObjetoUser(harness: Harness) -> None:
    login_data = harness.login_data()

    me = harness.me(login_data["accessToken"])

    assert me.status_code == 200
    login_user = login_data["user"]
    me_user = me.json()["data"]["user"]
    assert set(login_user) == USER_FIELDS
    assert set(me_user) == USER_FIELDS
    assert me_user == login_user
    assert login_user == {"id": USER_ID, "email": EMAIL, "roles": list(SERVICE_ROLES)}


# Criterio 2: `roles` e uma lista com ao menos um elemento.


def test_RolesSaoListaNaoVaziaNoLoginENoMe(harness: Harness) -> None:
    login_data = harness.login_data()
    me_user = harness.me(login_data["accessToken"]).json()["data"]["user"]

    for user in (login_data["user"], me_user):
        assert isinstance(user["roles"], list)
        assert len(user["roles"]) >= 1


# Criterio 3: todo codigo de papel devolvido esta em minusculas.


def test_RolesSaoDevolvidosEmMinusculasNoLoginNoTokenENoMe(harness: Harness) -> None:
    harness.set_roles(("Admin", " GESTOR-DE-PROPRIEDADE ", "admin"))

    login_data = harness.login_data()
    me_user = harness.me(login_data["accessToken"]).json()["data"]["user"]

    esperados = ["admin", "gestor-de-propriedade"]
    assert login_data["user"]["roles"] == esperados
    assert _claims(login_data["accessToken"])["roles"] == esperados
    assert me_user["roles"] == esperados
    assert all(role == role.lower() for role in me_user["roles"])


# Criterio 4: um perfil cadastrado depois da implantacao chega em `roles` sem erro.


def test_PerfilCadastradoDepoisDaImplantacaoEDevolvidoSemErro(harness: Harness) -> None:
    harness.set_roles(("perfil-cadastrado-depois-da-implantacao",))

    login_data = harness.login_data()
    me = harness.me(login_data["accessToken"])

    assert login_data["user"]["roles"] == ["perfil-cadastrado-depois-da-implantacao"]
    assert me.status_code == 200
    assert me.json()["data"]["user"]["roles"] == ["perfil-cadastrado-depois-da-implantacao"]


# Criterio 5: usuario sem papel valido nao conclui o login (RN-AUTH-12).


@pytest.mark.parametrize("roles", [(), ("",), ("   ",)], ids=["vazio", "codigo-vazio", "so-espacos"])
def test_UsuarioSemPerfilValidoNaoConcluiOLogin(harness: Harness, roles: tuple[str, ...]) -> None:
    harness.set_roles(roles)

    response = harness.login()

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert "accessToken" not in response.text


def test_UsuarioSemAutorizacaoNoServicoDeUsuariosNaoConcluiOLogin(harness: Harness) -> None:
    # `USER_INVALID_STATE` em `getUserAuthorization` (TASK-AUTH-018).
    harness.authorization_source.remove_authorization(USER_ID)

    response = harness.login()

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"


# Criterio 6: a raiz das permissoes e /auth/me/permissions; /me/permissions nao existe.


def test_PermissoesRespondemEmAuthMePermissions(harness: Harness) -> None:
    access_token = harness.login_data()["accessToken"]

    response = harness.client.get("/api/v1/auth/me/permissions", headers=_bearer(access_token))

    assert response.status_code == 200
    assert response.json()["data"]["permissions"] == [
        {"code": "structures.properties.read", "scope": "property"}
    ]


@pytest.mark.parametrize("path", ["/api/v1/me/permissions", "/me/permissions"])
def test_MePermissionsForaDeAuthRetorna404(harness: Harness, path: str) -> None:
    access_token = harness.login_data()["accessToken"]

    response = harness.client.get(path, headers=_bearer(access_token))

    assert response.status_code == 404


# Criterio 7: /auth/me com token expirado retorna HTTP 401.


def test_MeComAccessTokenExpiradoRetorna401(harness: Harness) -> None:
    login_data = harness.login_data()
    session_id = harness.token_service.validate_access_token(login_data["accessToken"])["session_id"]
    user = User(user_id=USER_ID, email=EMAIL, password_hash="", roles=SERVICE_ROLES)
    # Mesma sessao ativa, mas o access token venceu: quem recusa e o JWT.
    expired_token = harness.token_service.generate_access_token(
        user,
        session_id=session_id,
        issued_at=datetime.now(UTC) - timedelta(hours=1),
    )

    response = harness.me(expired_token)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


# Criterio 8: os `roles` devolvidos coincidem com os do access token apresentado.


def test_RolesDoLoginEDoMeCoincidemComOsDoAccessToken(harness: Harness) -> None:
    login_data = harness.login_data()
    me_user = harness.me(login_data["accessToken"]).json()["data"]["user"]
    token_roles = _claims(login_data["accessToken"])["roles"]

    assert login_data["user"]["roles"] == token_roles
    assert me_user["roles"] == token_roles


def test_MeLeRolesDoTokenSemConsultarPerfisAPorRequisicao(harness: Harness) -> None:
    # ADR-013: papel alterado vale na renovacao, nao na requisicao seguinte.
    access_token = harness.login_data()["accessToken"]
    harness.set_roles(("supervisor",))
    calls_before = harness.authorization_source.authorization_calls

    me = harness.me(access_token)

    assert me.json()["data"]["user"]["roles"] == list(SERVICE_ROLES)
    assert harness.authorization_source.authorization_calls == calls_before


# E-mail do /auth/me: `getUserIdentity` a cada consulta, sem cache (ADR-025).


def test_MeLeEmailNoServicoDeUsuariosACadaConsultaSemCache(harness: Harness) -> None:
    access_token = harness.login_data()["accessToken"]
    harness.identity_directory.put(UserIdentity(USER_ID, "adriana.nova@exemplo.com", "active"))
    calls_before = harness.identity_directory.calls

    first = harness.me(access_token)
    second = harness.me(access_token)

    assert first.json()["data"]["user"]["email"] == "adriana.nova@exemplo.com"
    assert second.json()["data"]["user"]["email"] == "adriana.nova@exemplo.com"
    assert harness.identity_directory.calls == calls_before + 2


def test_MeComServicoDeUsuariosIndisponivelRetorna503(harness: Harness) -> None:
    access_token = harness.login_data()["accessToken"]
    harness.identity_directory.available = False

    response = harness.me(access_token)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert EMAIL not in response.text


def test_MeDeUsuarioInativoNoServicoDeUsuariosRetorna401(harness: Harness) -> None:
    access_token = harness.login_data()["accessToken"]
    harness.identity_directory.put(UserIdentity(USER_ID, EMAIL, "inactive"))

    response = harness.me(access_token)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert EMAIL not in response.text
