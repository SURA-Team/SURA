from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from auth_api.application.auth_service import (
    AUTH_CONFIRM_ACTIVITY_FAILED_CODE,
    AuthService,
)
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
)
from auth_api.settings import AuthSettings


@dataclass
class EmptyUserRepository:
    def get_by_email(self, email: str) -> User | None:
        del email

        return None


@dataclass
class PasswordServiceStub:
    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        del plain_password, stored_password_hash

        return False


@dataclass
class TokenServiceSpy:
    AccessTokenCalls: int = 0
    RefreshTokenCalls: int = 0
    ValidateRefreshTokenCalls: int = 0

    def generate_access_token(self, *args, **kwargs) -> str:
        del args, kwargs
        self.AccessTokenCalls += 1
        raise AssertionError("confirm_activity nao deve gerar access token")

    def generate_refresh_token(self, *args, **kwargs) -> str:
        del args, kwargs
        self.RefreshTokenCalls += 1
        raise AssertionError("confirm_activity nao deve gerar refresh token")

    def validate_refresh_token(self, *args, **kwargs) -> User | None:
        del args, kwargs
        self.ValidateRefreshTokenCalls += 1
        raise AssertionError("confirm_activity nao deve validar refresh token")


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


def CriarSessao(
    *,
    SessionId: str = "session-001",
    UserId: str = "user-001",
    StartedAt: datetime,
) -> Session:
    return Session.create(
        session_id=SessionId,
        user_id=UserId,
        started_at=StartedAt,
        session_ttl_seconds=3600,
        activity_prompt_after_seconds=2700,
    )


def CriarAuthServiceComSessao(
    *,
    Relogio: MutableClock | None = None,
    RefreshRepository: InMemoryRefreshTokenRepository | None = None,
) -> tuple[AuthService, InMemorySessionRepository, InMemoryRefreshTokenRepository, TokenServiceSpy, MutableClock]:
    settings = AuthSettings()
    relogio = Relogio or MutableClock(datetime(2026, 5, 9, 15, 50, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        activity_prompt_after_seconds=settings.session_activity_prompt_after_seconds,
    )
    refresh_repository = RefreshRepository or InMemoryRefreshTokenRepository()
    token_service = TokenServiceSpy()
    auth_service = AuthService(
        EmptyUserRepository(),
        PasswordServiceStub(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_repository,
        clock=relogio,
    )

    return auth_service, session_repository, refresh_repository, token_service, relogio


def test_ConfirmActivityEstendeSessaoAtivaSemGerarOuAlterarTokens() -> None:
    auth_service, session_repository, refresh_repository, token_service, relogio = (
        CriarAuthServiceComSessao()
    )
    sessao = CriarSessao(StartedAt=relogio.CurrentTime - timedelta(minutes=50))
    refresh_record = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id=sessao.user_id,
        session_id=sessao.session_id,
        token_hash="hash-simulado",
        issued_at=relogio.CurrentTime - timedelta(minutes=50),
    )
    session_repository.save(sessao)
    refresh_repository.save(refresh_record)

    response = auth_service.confirm_activity(sessao.session_id, user_id=sessao.user_id)

    sessao_atualizada = session_repository.get_by_id(sessao.session_id)
    refresh_record_atualizado = refresh_repository.find_by_hash("hash-simulado")

    assert response["success"] is True
    assert sessao_atualizada is not None
    assert sessao_atualizada.expires_at == relogio.CurrentTime + timedelta(hours=1)
    assert sessao_atualizada.confirmed_at == relogio.CurrentTime
    assert sessao_atualizada.last_activity_at == relogio.CurrentTime
    assert sessao_atualizada.activity_confirmation_required_at == relogio.CurrentTime + timedelta(
        seconds=2700
    )
    assert response["data"]["session_expires_at"] == sessao_atualizada.expires_at.isoformat()
    assert response["data"]["session_expires_in"] == 3600
    assert response["data"]["activity_prompt_after"] == 2700
    assert response["data"]["requires_activity_confirmation"] is False
    assert "access_token" not in response["data"]
    assert "refresh_token" not in response["data"]
    assert "token_type" not in response["data"]
    assert refresh_record_atualizado is not None
    assert refresh_record_atualizado.status == RefreshTokenStatus.ACTIVE
    assert refresh_record_atualizado.token_hash == "hash-simulado"
    assert token_service.AccessTokenCalls == 0
    assert token_service.RefreshTokenCalls == 0
    assert token_service.ValidateRefreshTokenCalls == 0


def test_ConfirmActivityFalhaQuandoSessaoEstaExpirada() -> None:
    auth_service, session_repository, _, _, relogio = CriarAuthServiceComSessao()
    sessao = CriarSessao(StartedAt=relogio.CurrentTime - timedelta(seconds=3601))
    session_repository.save(sessao)

    response = auth_service.confirm_activity(sessao.session_id, user_id=sessao.user_id)
    sessao_atualizada = session_repository.get_by_id(sessao.session_id)

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_CONFIRM_ACTIVITY_FAILED_CODE
    assert sessao_atualizada is not None
    assert sessao_atualizada.status == SessionStatus.EXPIRED


def test_ConfirmActivityFalhaQuandoSessaoEstaRevogadaComprometidaOuEmLogout() -> None:
    for status in [SessionStatus.REVOKED, SessionStatus.COMPROMISED, SessionStatus.LOGGED_OUT]:
        auth_service, session_repository, _, _, relogio = CriarAuthServiceComSessao()
        sessao = CriarSessao(
            SessionId=f"session-{status.value.lower()}",
            StartedAt=relogio.CurrentTime - timedelta(minutes=10),
        )

        if status == SessionStatus.REVOKED:
            sessao.revoke(at=relogio.CurrentTime, reason="teste")
        elif status == SessionStatus.COMPROMISED:
            sessao.mark_compromised(at=relogio.CurrentTime, reason="teste")
        else:
            sessao.mark_logged_out(at=relogio.CurrentTime, reason="teste")

        session_repository.save(sessao)

        response = auth_service.confirm_activity(sessao.session_id, user_id=sessao.user_id)

        assert response["success"] is False
        assert response["error"]["code"] == AUTH_CONFIRM_ACTIVITY_FAILED_CODE


def test_ConfirmActivityFalhaQuandoUserIdNaoBateComSessao() -> None:
    auth_service, session_repository, _, _, relogio = CriarAuthServiceComSessao()
    sessao = CriarSessao(StartedAt=relogio.CurrentTime - timedelta(minutes=10))
    session_repository.save(sessao)

    response = auth_service.confirm_activity(sessao.session_id, user_id="user-002")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_CONFIRM_ACTIVITY_FAILED_CODE


def test_ConfirmActivityFalhaComErroSeguroParaSessaoInexistenteOuVazia() -> None:
    auth_service, _, _, _, _ = CriarAuthServiceComSessao()

    response_inexistente = auth_service.confirm_activity("session-inexistente")
    response_vazia = auth_service.confirm_activity("   ")

    assert response_inexistente["success"] is False
    assert response_inexistente["error"]["code"] == AUTH_CONFIRM_ACTIVITY_FAILED_CODE
    assert response_vazia["success"] is False
    assert response_vazia["error"]["code"] == AUTH_CONFIRM_ACTIVITY_FAILED_CODE
