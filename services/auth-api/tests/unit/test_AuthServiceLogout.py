from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.infrastructure.repositories import build_session_refresh_unit
from auth_api.application.auth_service import AUTH_LOGOUT_FAILED_CODE, AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
)
from auth_api.settings import AuthSettings


@dataclass
class CapturingUserRepository:
    UserByEmail: dict[str, User] = field(default_factory=dict)

    def get_by_email(self, email: str) -> User | None:
        return self.UserByEmail.get(email)


@dataclass
class CapturingPasswordService:
    VerificationResult: bool = True

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        del plain_password, stored_password_hash

        return self.VerificationResult


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


def CriarUsuario() -> User:
    return User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hashed-password",
        status=UserStatus.ACTIVE,
        roles=("OPERADOR",),
    )


def CriarAuthService() -> tuple[
    AuthService,
    JwtTokenService,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    MutableClock,
    User,
]:
    settings = AuthSettings()
    usuario = CriarUsuario()
    relogio = MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    token_service = JwtTokenService(settings=settings)
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        CapturingPasswordService(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository, clock=relogio),
        clock=relogio,
    )

    return auth_service, token_service, session_repository, refresh_token_repository, relogio, usuario


def LoginValido(AuthServiceInstance: AuthService, Usuario: User) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def BuscarRefresh(
    RefreshRepository: InMemoryRefreshTokenRepository,
    TokenServiceInstance: JwtTokenService,
    RefreshToken: str,
):
    refresh_record = RefreshRepository.find_by_hash(
        TokenServiceInstance.hash_refresh_token(RefreshToken)
    )

    assert refresh_record is not None

    return refresh_record


def test_LogoutRevogaSessaoAtualERefreshTokensAtivos() -> None:
    auth_service, token_service, session_repository, refresh_repository, _, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    contexto = auth_service.get_authenticated_context(login_data["access_token"])
    refresh_record_before = BuscarRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )

    assert contexto is not None
    assert refresh_record_before.status == RefreshTokenStatus.ACTIVE

    response = auth_service.logout(contexto)

    session_after_logout = session_repository.get_by_id(contexto.session_id)
    refresh_record_after = BuscarRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )

    assert response["success"] is True
    assert response["data"]["logged_out"] is True
    assert response["data"]["session_id"] == contexto.session_id
    assert session_after_logout is not None
    assert session_after_logout.status == SessionStatus.LOGGED_OUT
    assert session_after_logout.end_reason == "logout"
    assert refresh_record_after.status == RefreshTokenStatus.REVOKED


def test_LogoutFazContextoERefreshFalharemNaSessaoEncerrada() -> None:
    auth_service, _, session_repository, _, _, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    contexto = auth_service.get_authenticated_context(login_data["access_token"])

    assert contexto is not None

    atividade_antes = session_repository.get_by_id(contexto.session_id).last_activity_at

    assert auth_service.logout(contexto)["success"] is True

    response_refresh = auth_service.refresh(login_data["refresh_token"])
    sessao = session_repository.get_by_id(contexto.session_id)

    assert auth_service.get_authenticated_context(login_data["access_token"]) is None
    assert response_refresh["success"] is False
    # Uma gravacao de atividade que chegue depois do logout nao revive a sessao.
    assert auth_service.record_authenticated_activity(contexto.session_id) is False
    assert sessao.status == SessionStatus.LOGGED_OUT
    assert session_repository.get_by_id(contexto.session_id).last_activity_at == atividade_antes


def test_LogoutNaoEncerraOutrasSessoesDoMesmoUsuario() -> None:
    auth_service, token_service, session_repository, refresh_repository, _, usuario = (
        CriarAuthService()
    )
    primeiro_login = LoginValido(auth_service, usuario)
    segundo_login = LoginValido(auth_service, usuario)
    primeiro_contexto = auth_service.get_authenticated_context(primeiro_login["access_token"])
    segundo_contexto = auth_service.get_authenticated_context(segundo_login["access_token"])

    assert primeiro_contexto is not None
    assert segundo_contexto is not None

    response = auth_service.logout(primeiro_contexto)
    primeiro_refresh = BuscarRefresh(
        refresh_repository,
        token_service,
        primeiro_login["refresh_token"],
    )
    segundo_refresh = BuscarRefresh(
        refresh_repository,
        token_service,
        segundo_login["refresh_token"],
    )
    primeira_sessao = session_repository.get_by_id(primeiro_contexto.session_id)
    segunda_sessao = session_repository.get_by_id(segundo_contexto.session_id)

    assert response["success"] is True
    assert primeira_sessao is not None
    assert segunda_sessao is not None
    assert primeira_sessao.status == SessionStatus.LOGGED_OUT
    assert segunda_sessao.status == SessionStatus.ACTIVE
    assert primeiro_refresh.status == RefreshTokenStatus.REVOKED
    assert segundo_refresh.status == RefreshTokenStatus.ACTIVE
    assert auth_service.get_authenticated_context(segundo_login["access_token"]) is not None


def test_LogoutFalhaComContextoDeSessaoExpirada() -> None:
    auth_service, _, session_repository, _, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    contexto = auth_service.get_authenticated_context(login_data["access_token"])

    assert contexto is not None

    relogio.CurrentTime += timedelta(seconds=3601)

    response = auth_service.logout(contexto)
    session = session_repository.get_by_id(contexto.session_id)

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_LOGOUT_FAILED_CODE
    assert session is not None
    assert session.status == SessionStatus.EXPIRED
