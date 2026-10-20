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
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRateLimiter,
    PostgresCredentialRepository,
    PostgresDeviceRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings


def test_FluxoHttpPreservaRolesERotacionaRefreshTokenComRepositorioPostgres() -> None:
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
        initial_refresh_hash = context["token_service"].hash_refresh_token(
            login_data["refreshToken"]
        )
        initial_refresh_record = context["refresh_token_repository"].find_by_hash(
            initial_refresh_hash
        )

        assert login_response.status_code == 200
        assert initial_refresh_record is not None
        assert initial_refresh_record.user_roles == ("admin", "operador")
        assert initial_refresh_record.token_hash == initial_refresh_hash
        assert initial_refresh_record.token_hash != login_data["refreshToken"]

        # TASK-AUTH-016: o dispositivo e criado no banco, e a sessao e o refresh token
        # apontam para ele.
        device = context["device_repository"].get_by_user_and_identifier(
            "user-postgres-001",
            "dispositivo-teste",
        )
        session = context["session_repository"].get_by_id(initial_refresh_record.session_id)

        assert device is not None
        assert initial_refresh_record.device_id == device.device_id
        assert session is not None
        assert session.device_id == device.device_id

        initial_me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login_data['accessToken']}"},
        )
        assert initial_me_response.status_code == 200
        assert initial_me_response.json()["data"]["user"]["roles"] == ["admin", "operador"]

        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": login_data["refreshToken"]},
        )
        refreshed_data = refresh_response.json()["data"]
        rotated_initial_record = context["refresh_token_repository"].find_by_hash(
            initial_refresh_hash
        )
        refreshed_refresh_hash = context["token_service"].hash_refresh_token(
            refreshed_data["refreshToken"]
        )
        refreshed_refresh_record = context["refresh_token_repository"].find_by_hash(
            refreshed_refresh_hash
        )

        assert refresh_response.status_code == 200
        assert refreshed_data["refreshToken"] != login_data["refreshToken"]
        assert rotated_initial_record.status == RefreshTokenStatus.ROTATED
        assert rotated_initial_record.revoked_at is not None
        assert refreshed_refresh_record is not None
        assert refreshed_refresh_record.status == RefreshTokenStatus.ACTIVE
        assert refreshed_refresh_record.user_roles == ("admin", "operador")
        assert refreshed_refresh_record.device_id == device.device_id

        refreshed_me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {refreshed_data['accessToken']}"},
        )
        assert refreshed_me_response.status_code == 200
        assert refreshed_me_response.json()["data"]["user"]["roles"] == ["admin", "operador"]
    finally:
        app.dependency_overrides.clear()


def test_RequisicaoAutenticadaNaoConsomeRefreshTokenPersistidoERefreshPosteriorRotaciona() -> None:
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

        # A requisicao autenticada renova a inatividade sem tocar no refresh token.
        me_response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {login_data['accessToken']}"},
        )
        refresh_record_after_me = context["refresh_token_repository"].find_by_hash(refresh_hash)

        assert me_response.status_code == 200
        assert refresh_record_after_me.status == RefreshTokenStatus.ACTIVE
        assert refresh_record_after_me.revoked_at is None
        assert refresh_record_after_me.replaced_by_token_id is None

        refresh_response = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": login_data["refreshToken"]},
        )
        rotated_refresh_record = context["refresh_token_repository"].find_by_hash(refresh_hash)

        assert refresh_response.status_code == 200
        assert rotated_refresh_record.status == RefreshTokenStatus.ROTATED
        assert rotated_refresh_record.revoked_at is not None
    finally:
        app.dependency_overrides.clear()


def test_LogoutRevogaRefreshTokensPersistidosEReuseMarcaSessaoComprometida() -> None:
    context = _build_context()

    try:
        app.dependency_overrides[get_auth_settings] = lambda: context["settings"]
        app.dependency_overrides[get_auth_service] = context["build_auth_service"]
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        first_login_data = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@sura.local", "password": "Admin@123456", "deviceIdentifier": "dispositivo-teste"},
        ).json()["data"]
        first_refresh_hash = context["token_service"].hash_refresh_token(
            first_login_data["refreshToken"]
        )

        logout_response = client.post(
            "/api/v1/auth/logout",
            headers={"Authorization": f"Bearer {first_login_data['accessToken']}"},
        )
        logged_out_refresh_record = context["refresh_token_repository"].find_by_hash(
            first_refresh_hash
        )

        assert logout_response.status_code == 200
        assert logged_out_refresh_record.status == RefreshTokenStatus.REVOKED
        assert logged_out_refresh_record.revoked_at is not None

        second_login_data = client.post(
            "/api/v1/auth/login",
            json={"email": "admin@sura.local", "password": "Admin@123456", "deviceIdentifier": "dispositivo-teste"},
        ).json()["data"]
        first_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": second_login_data["refreshToken"]},
        )
        second_refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refreshToken": second_login_data["refreshToken"]},
        )
        second_session_id = context["token_service"].validate_access_token(
            second_login_data["accessToken"]
        )["session_id"]
        compromised_session = context["session_repository"].get_by_id(second_session_id)

        assert first_refresh.status_code == 200
        assert second_refresh.status_code == 401
        assert compromised_session.status == SessionStatus.COMPROMISED
    finally:
        app.dependency_overrides.clear()


def test_RevogacaoDeDispositivoComRepositoriosPostgresAlcancaSoAqueleDispositivo() -> None:
    # TASK-AUTH-016: revoke_device revoga sessao e refresh token so do dispositivo
    # informado; o outro dispositivo do mesmo usuario continua renovando.
    context = _build_context()

    try:
        app.dependency_overrides[get_auth_settings] = lambda: context["settings"]
        app.dependency_overrides[get_auth_service] = context["build_auth_service"]
        app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
        client = TestClient(app)

        def login(device_identifier: str) -> dict:
            response = client.post(
                "/api/v1/auth/login",
                json={
                    "email": "admin@sura.local",
                    "password": "Admin@123456",
                    "deviceIdentifier": device_identifier,
                },
            )
            assert response.status_code == 200
            return response.json()["data"]

        revogado = login("dispositivo-revogado")
        mantido = login("dispositivo-mantido")
        revogado_record = context["refresh_token_repository"].find_by_hash(
            context["token_service"].hash_refresh_token(revogado["refreshToken"])
        )
        assert revogado_record is not None

        result = context["build_auth_service"]().revoke_device(
            "user-postgres-001",
            "dispositivo-revogado",
            reason="device_revoked",
        )

        assert result.found is True
        assert result.sessions_revoked == 1
        assert result.refresh_tokens_revoked == 1

        revoked_token = context["refresh_token_repository"].find_by_hash(revogado_record.token_hash)
        revoked_session = context["session_repository"].get_by_id(revogado_record.session_id)
        device = context["device_repository"].get_by_user_and_identifier(
            "user-postgres-001",
            "dispositivo-revogado",
        )

        assert revoked_token is not None
        assert revoked_token.status == RefreshTokenStatus.REVOKED
        assert revoked_session is not None
        assert revoked_session.status == SessionStatus.REVOKED
        assert device is not None
        assert device.is_revoked() is True

        revogado_refresh = client.post("/api/v1/auth/refresh", json={"refreshToken": revogado["refreshToken"]})
        mantido_refresh = client.post("/api/v1/auth/refresh", json={"refreshToken": mantido["refreshToken"]})

        assert revogado_refresh.status_code == 401
        assert revogado_refresh.json()["error"]["code"] == "AUTH_REFRESH_FAILED"
        assert mantido_refresh.status_code == 200
    finally:
        app.dependency_overrides.clear()


def _build_context() -> dict[str, object]:
    settings = AuthSettings(
        database_url="sqlite+pysqlite:///:memory:",
        user_repository_backend="postgres",
        session_repository_backend="postgres",
        refresh_token_repository_backend="postgres",
    )
    password_service = PasswordService()
    engine = create_database_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    user_repository = DirectoryUserRepository(
        InMemoryUserDirectory([UserIdentity("user-postgres-001", "admin@sura.local", "active")]),
        PostgresCredentialRepository(session_factory),
    )
    session_repository = PostgresSessionRepository(
        session_factory,
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = PostgresRefreshTokenRepository(session_factory)
    device_repository = PostgresDeviceRepository(session_factory)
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
            device_repository=device_repository,
        )

    return {
        "settings": settings,
        "token_service": token_service,
        "session_repository": session_repository,
        "refresh_token_repository": refresh_token_repository,
        "device_repository": device_repository,
        "build_auth_service": build_auth_service,
    }
