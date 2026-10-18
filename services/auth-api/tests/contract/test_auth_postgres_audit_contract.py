from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRateLimiter,
    PostgresAuditRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings


def test_LoginRefreshELogoutPersistemEventosDeAuditoriaPostgres() -> None:
    context = _build_context()

    try:
        app.dependency_overrides[get_auth_settings] = lambda: context["settings"]
        app.dependency_overrides[get_auth_service] = context["build_auth_service"]
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        login_response = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@sura.local", "password": "Admin@123456", "deviceIdentifier": "dispositivo-teste"},
        )
        login_data = login_response.json()["data"]

        assert login_response.status_code == 200
        assert AuditEventType.LOGIN_SUCCEEDED in _event_types(context["audit_repository"])
        assert AuditEventType.SESSION_CREATED in _event_types(context["audit_repository"])

        me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login_data['accessToken']}"},
        )

        assert me_response.status_code == 200

        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": login_data["refreshToken"]},
        )
        refreshed_data = refresh_response.json()["data"]
        event_types_after_refresh = _event_types(context["audit_repository"])

        assert refresh_response.status_code == 200
        assert AuditEventType.REFRESH_TOKEN_ROTATED in event_types_after_refresh
        assert AuditEventType.TOKEN_REFRESH_SUCCEEDED in event_types_after_refresh

        logout_response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {refreshed_data['accessToken']}"},
        )
        event_types_after_logout = _event_types(context["audit_repository"])

        assert logout_response.status_code == 200
        assert AuditEventType.SESSION_LOGGED_OUT in event_types_after_logout
        assert AuditEventType.LOGOUT_SUCCEEDED in event_types_after_logout
    finally:
        app.dependency_overrides.clear()


def test_LoginFalhoPersistEventLoginFailedNoPostgres() -> None:
    context = _build_context()

    try:
        app.dependency_overrides[get_auth_settings] = lambda: context["settings"]
        app.dependency_overrides[get_auth_service] = context["build_auth_service"]
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        response = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@sura.local", "password": "senha-incorreta", "deviceIdentifier": "dispositivo-teste"},
        )
        events = context["audit_repository"].list_events()

        assert response.status_code == 401
        assert [event.event_type for event in events] == [AuditEventType.LOGIN_FAILED]
        assert events[0].user_id is None
        assert "senha-incorreta" not in repr(events)
    finally:
        app.dependency_overrides.clear()


def test_RefreshReusePersistEventosDeAuditoriaPostgresSemTokensOuHashes() -> None:
    context = _build_context()

    try:
        app.dependency_overrides[get_auth_settings] = lambda: context["settings"]
        app.dependency_overrides[get_auth_service] = context["build_auth_service"]
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        login_data = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@sura.local", "password": "Admin@123456", "deviceIdentifier": "dispositivo-teste"},
        ).json()["data"]
        refresh_hash = context["token_service"].hash_refresh_token(login_data["refreshToken"])

        first_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": login_data["refreshToken"]},
        )
        second_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": login_data["refreshToken"]},
        )
        events = context["audit_repository"].list_events()
        serialized_events = repr(events)
        event_types = [event.event_type for event in events]

        assert first_refresh.status_code == 200
        assert second_refresh.status_code == 401
        assert AuditEventType.REFRESH_TOKEN_REUSE_DETECTED in event_types
        assert AuditEventType.SESSION_COMPROMISED in event_types
        assert AuditEventType.TOKEN_REFRESH_DENIED in event_types
        assert login_data["accessToken"] not in serialized_events
        assert login_data["refreshToken"] not in serialized_events
        assert first_refresh.json()["data"]["accessToken"] not in serialized_events
        assert first_refresh.json()["data"]["refreshToken"] not in serialized_events
        assert refresh_hash not in serialized_events
    finally:
        app.dependency_overrides.clear()


def _build_context() -> dict[str, object]:
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        user_repository_backend="postgres",
        session_repository_backend="postgres",
        refresh_token_repository_backend="postgres",
        audit_repository_backend="postgres",
    )
    password_service = PasswordService()
    engine = create_database_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    user_repository = PostgresUserRepository(session_factory)
    session_repository = PostgresSessionRepository(
        session_factory,
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = PostgresRefreshTokenRepository(session_factory)
    audit_repository = PostgresAuditRepository(session_factory)
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository,
    )
    user_repository.save(
        User(
            user_id="user-postgres-001",
            email="admin@sura.local",
            password_hash=password_service.hash_password("Admin@123456"),
            status=UserStatus.ACTIVE,
            roles=("admin", "operador"),
        )
    )

    def build_auth_service() -> AuthService:
        request_token_service = JwtTokenService(
            settings=settings,
            refresh_token_repository=refresh_token_repository,
        )

        return AuthService(
            user_repository,
            password_service,
            request_token_service,
            settings=settings,
            session_repository=session_repository,
            refresh_token_repository=refresh_token_repository,
            session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository),
            audit_repository=audit_repository,
        )

    return {
        "settings": settings,
        "token_service": token_service,
        "audit_repository": audit_repository,
        "build_auth_service": build_auth_service,
    }


def _event_types(audit_repository: PostgresAuditRepository) -> list[AuditEventType]:
    return [event.event_type for event in audit_repository.list_events()]
