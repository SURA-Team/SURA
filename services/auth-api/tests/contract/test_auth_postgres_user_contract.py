from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from auth_api.infrastructure.repositories import build_session_refresh_unit
from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    PostgresUserRepository,
)
from auth_api.main import app
from auth_api.settings import AuthSettings


def test_LoginEMeFuncionamComUsuarioPersistidoEmRepositorioPostgres() -> None:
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
    user_repository = PostgresUserRepository(create_session_factory(engine))
    user_repository.save(
        User(
            user_id="user-postgres-001",
            email="admin@sura.local",
            password_hash=password_service.hash_password("Admin@123456"),
            status=UserStatus.ACTIVE,
            roles=("admin", "operador"),
        )
    )
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository,
    )
    auth_service = AuthService(
        user_repository,
        password_service,
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository),
    )

    try:
        app.dependency_overrides[get_auth_settings] = lambda: settings
        app.dependency_overrides[get_auth_service] = lambda: auth_service
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        login_response = client.post(
            "/auth/login",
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
            "/auth/me",
            headers={"Authorization": f"Bearer {login_data['accessToken']}"},
        )
        assert me_response.status_code == 200
        assert me_response.json()["data"]["User"]["Roles"] == ["admin", "operador"]
    finally:
        app.dependency_overrides.clear()


def test_LoginComUsuarioPersistidoInativoFalhaComErroSeguro() -> None:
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
    user_repository = PostgresUserRepository(create_session_factory(engine))
    user_repository.save(
        User(
            user_id="user-postgres-002",
            email="inativo@sura.local",
            password_hash=password_service.hash_password("Admin@123456"),
            status=UserStatus.INACTIVE,
            roles=("admin",),
        )
    )
    in_memory_session_repository = InMemorySessionRepository()
    in_memory_refresh_token_repository = InMemoryRefreshTokenRepository()
    auth_service = AuthService(
        user_repository,
        password_service,
        JwtTokenService(settings=settings),
        settings=settings,
        session_repository=in_memory_session_repository,
        refresh_token_repository=in_memory_refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(
            in_memory_session_repository,
            in_memory_refresh_token_repository,
        ),
    )

    try:
        app.dependency_overrides[get_auth_settings] = lambda: settings
        app.dependency_overrides[get_auth_service] = lambda: auth_service
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        response = client.post(
            "/auth/login",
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
