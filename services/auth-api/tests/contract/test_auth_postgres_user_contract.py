from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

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
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    PostgresCredentialRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings


def test_LoginEMeFuncionamComCredencialPersistidaEmRepositorioPostgres() -> None:
    settings, auth_service = _build_context(
        UserIdentity("user-postgres-001", "admin@sura.local", "active"),
        roles=("admin", "operador"),
    )

    try:
        _override(settings, auth_service)
        client = TestClient(app)

        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "ADMIN@SURA.LOCAL",
                "password": "Admin@123456",
                "deviceIdentifier": "dispositivo-teste",
            },
        )
        assert login_response.status_code == 200
        login_data = login_response.json()["data"]
        assert login_data["user"]["id"] == "user-postgres-001"
        assert login_data["user"]["email"] == "admin@sura.local"

        me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login_data['accessToken']}"},
        )
        assert me_response.status_code == 200
        assert me_response.json()["data"]["user"]["roles"] == ["admin", "operador"]
    finally:
        app.dependency_overrides.clear()


def test_LoginDeUsuarioInativoNoServicoDeUsuariosFalhaComErroSeguro() -> None:
    settings, auth_service = _build_context(
        UserIdentity("user-postgres-002", "inativo@sura.local", "inactive"),
        roles=("admin",),
    )

    try:
        _override(settings, auth_service)
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "inativo@sura.local",
                "password": "Admin@123456",
                "deviceIdentifier": "dispositivo-teste",
            },
        )

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTH_LOGIN_FAILED"
    finally:
        app.dependency_overrides.clear()


def _build_context(
    identity: UserIdentity,
    *,
    roles: tuple[str, ...],
) -> tuple[AuthSettings, AuthService]:
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        user_repository_backend="postgres",
    )
    password_service = PasswordService()
    engine = create_database_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    credentials = PostgresCredentialRepository(create_session_factory(engine))
    credentials.save(
        UserCredential(
            user_id=identity.user_id,
            password_hash=password_service.hash_password("Admin@123456"),
            roles=roles,
        )
    )
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    auth_service = AuthService(
        DirectoryUserRepository(InMemoryUserDirectory([identity]), credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_token_repository),
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository),
    )

    return settings, auth_service


def _override(settings: AuthSettings, auth_service: AuthService) -> None:
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
