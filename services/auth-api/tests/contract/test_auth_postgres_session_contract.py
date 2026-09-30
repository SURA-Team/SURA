from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.pool import StaticPool

from auth_api.application.auth_service import AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
)
from auth_api.settings import AuthSettings


def test_LoginMeConfirmActivityELogoutFuncionamComSessaoPersistida() -> None:
    context = _build_context()
    login_response = context["auth_service"].login("admin@sura.local", "Admin@123456")

    assert login_response["success"] is True
    login_data = login_response["data"]
    session_id = _session_id_from_access_token(
        context["token_service"],
        login_data["access_token"],
        context["clock"].CurrentTime,
    )
    persisted_session = context["session_repository"].get_by_id(session_id)
    original_expires_at = persisted_session.expires_at

    assert persisted_session is not None
    assert persisted_session.status == SessionStatus.ACTIVE

    auth_context = context["auth_service"].get_authenticated_context(login_data["access_token"])
    assert auth_context is not None
    assert auth_context.session_id == session_id

    context["clock"].CurrentTime += timedelta(minutes=10)
    confirm_response = context["auth_service"].confirm_activity_with_refresh_token(
        login_data["refresh_token"]
    )
    confirmed_session = context["session_repository"].get_by_id(session_id)

    assert confirm_response["success"] is True
    assert confirmed_session.confirmed_at is not None
    assert confirmed_session.expires_at > original_expires_at

    logout_response = context["auth_service"].logout(auth_context)
    logged_out_session = context["session_repository"].get_by_id(session_id)

    assert logout_response["success"] is True
    assert logged_out_session.status == SessionStatus.LOGGED_OUT
    assert context["auth_service"].get_authenticated_context(login_data["access_token"]) is None


def test_RefreshComSessaoPersistidaNaoEstendeSessao() -> None:
    context = _build_context()
    login_response = context["auth_service"].login("admin@sura.local", "Admin@123456")
    login_data = login_response["data"]
    session_id = _session_id_from_access_token(
        context["token_service"],
        login_data["access_token"],
        context["clock"].CurrentTime,
    )
    original_session = context["session_repository"].get_by_id(session_id)

    refresh_response = context["auth_service"].refresh(login_data["refresh_token"])
    refreshed_session = context["session_repository"].get_by_id(session_id)

    assert refresh_response["success"] is True
    assert refreshed_session.expires_at == original_session.expires_at
    assert refreshed_session.last_activity_at >= original_session.last_activity_at


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


def _build_context() -> dict[str, object]:
    settings = AuthSettings()
    password_service = PasswordService()
    clock = MutableClock(datetime(2026, 5, 30, 13, 0, tzinfo=UTC))
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    user_repository = PostgresUserRepository(session_factory)
    session_repository = PostgresSessionRepository(
        session_factory,
        activity_prompt_after_seconds=settings.session_activity_prompt_after_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository,
    )
    user_repository.save(
        User(
            user_id="user-001",
            email="admin@sura.local",
            password_hash=password_service.hash_password("Admin@123456"),
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    auth_service = AuthService(
        user_repository,
        password_service,
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        clock=clock,
    )

    return {
        "auth_service": auth_service,
        "clock": clock,
        "session_repository": session_repository,
        "token_service": token_service,
    }


def _session_id_from_access_token(
    token_service: JwtTokenService,
    access_token: str,
    current_time: datetime,
) -> str:
    payload = token_service.validate_access_token(access_token, current_time=current_time)
    assert payload is not None
    session_id = payload["session_id"]
    assert isinstance(session_id, str)
    return session_id
