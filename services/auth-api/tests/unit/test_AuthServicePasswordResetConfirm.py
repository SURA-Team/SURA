from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from auth_api.infrastructure.repositories import build_session_refresh_unit
from auth_api.application.auth_service import (
    AUTH_PASSWORD_RESET_FAILED_CODE,
    AUTH_PASSWORD_RESET_MESSAGE,
    AuthService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent
from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.domain.session import Session
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryPasswordResetTokenRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryUserRepository,
)
from auth_api.settings import AuthSettings


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


class FailingAuditRepository:
    def record(self, event: AuditEvent) -> None:
        del event
        raise RuntimeError("audit unavailable")


def test_TokenValidoTrocaPasswordHash() -> None:
    service, user_repo, reset_repo, _, _, clock, user = _build_service()
    raw_token, _ = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)
    old_hash = user.password_hash

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    updated_user = user_repo.get_by_id(user.user_id)
    assert response["success"] is True
    assert response["data"]["message"] == AUTH_PASSWORD_RESET_MESSAGE
    assert updated_user is not None
    assert updated_user.password_hash != old_hash
    assert PasswordService().verify_password("NovaSenha@123", updated_user.password_hash)


def test_TokenValidoMarcaResetTokenComoUsed() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token, token_hash = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)

    service.confirm_password_reset(raw_token, "NovaSenha@123")

    reset_token = reset_repo.find_by_hash(token_hash)
    assert reset_token is not None
    assert reset_token.status == PasswordResetTokenStatus.USED


def test_TokenValidoRevogaOutrosResetTokensAtivosDoUsuario() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token, _ = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)
    _outro_raw, outro_hash = _issue_active_reset_token(
        reset_repo, user.user_id, clock.CurrentTime, reset_token_id="rt-outro"
    )

    service.confirm_password_reset(raw_token, "NovaSenha@123")

    outro_token = reset_repo.find_by_hash(outro_hash)
    assert outro_token is not None
    assert outro_token.status == PasswordResetTokenStatus.REVOKED


def test_TokenValidoRevogaSessoesAtivasDoUsuario() -> None:
    service, _, reset_repo, session_repo, _, clock, user = _build_service()
    raw_token, _ = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)
    sessao = Session.create(
        session_id="sessao-001",
        user_id=user.user_id,
        started_at=clock.CurrentTime - timedelta(seconds=60),
    )
    session_repo.save(sessao)

    service.confirm_password_reset(raw_token, "NovaSenha@123")

    sessao_apos = session_repo.get_by_id("sessao-001")
    assert sessao_apos is not None
    from auth_api.domain.session import SessionStatus
    assert sessao_apos.status == SessionStatus.REVOKED


def test_TokenValidoRevogaRefreshTokensAtivosDoUsuario() -> None:
    service, _, reset_repo, _, refresh_repo, clock, user = _build_service()
    raw_token, _ = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)
    from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
    rt = RefreshToken.create(
        refresh_token_id="rt-001",
        user_id=user.user_id,
        session_id="sessao-001",
        token_hash="hash-rt-001",
        issued_at=clock.CurrentTime - timedelta(seconds=10),
        refresh_token_ttl_seconds=86400,
    )
    refresh_repo.save(rt)

    service.confirm_password_reset(raw_token, "NovaSenha@123")

    rt_apos = refresh_repo.find_by_hash("hash-rt-001")
    assert rt_apos is not None
    assert rt_apos.status == RefreshTokenStatus.REVOKED


def test_TokenInvalidoFalhaComErroSeguro() -> None:
    service, _, _, _, _, _, _ = _build_service()

    response = service.confirm_password_reset("token-inexistente", "NovaSenha@123")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_TokenExpiradoFalhaComErroSeguro() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token = "token-expirado"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expired_token = PasswordResetToken.create(
        reset_token_id="rt-expirado",
        user_id=user.user_id,
        token_hash=token_hash,
        requested_at=clock.CurrentTime - timedelta(seconds=3600),
        reset_token_ttl_seconds=1800,
    )
    reset_repo.save(expired_token)

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_TokenUsadoFalhaComErroSeguro() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token = "token-usado"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    used_token = PasswordResetToken.create(
        reset_token_id="rt-usado",
        user_id=user.user_id,
        token_hash=token_hash,
        requested_at=clock.CurrentTime - timedelta(seconds=60),
        reset_token_ttl_seconds=1800,
    )
    used_token.mark_used(used_at=clock.CurrentTime - timedelta(seconds=30))
    reset_repo.save(used_token)

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_TokenRevogadoFalhaComErroSeguro() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token = "token-revogado"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    revoked_token = PasswordResetToken.create(
        reset_token_id="rt-revogado",
        user_id=user.user_id,
        token_hash=token_hash,
        requested_at=clock.CurrentTime - timedelta(seconds=60),
        reset_token_ttl_seconds=1800,
    )
    revoked_token.mark_revoked(revoked_at=clock.CurrentTime - timedelta(seconds=30))
    reset_repo.save(revoked_token)

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_UsuarioInexistenteFalhaComErroSeguro() -> None:
    service, _, reset_repo, _, _, clock, _ = _build_service()
    raw_token, _ = _issue_active_reset_token(
        reset_repo, "user-que-nao-existe", clock.CurrentTime
    )

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    assert response["success"] is False
    assert response["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_UsuarioInativoOuBloqueadoFalhaComErroSeguro() -> None:
    inactive_user = _create_user(UserId="user-inactive", Status=UserStatus.INACTIVE)
    blocked_user = _create_user(UserId="user-blocked", Status=UserStatus.BLOCKED)
    service, _, reset_repo, _, _, clock, _ = _build_service(
        Users=(inactive_user, blocked_user),
    )
    raw_inactive, _ = _issue_active_reset_token(
        reset_repo, inactive_user.user_id, clock.CurrentTime, reset_token_id="rt-inactive"
    )
    raw_blocked, _ = _issue_active_reset_token(
        reset_repo, blocked_user.user_id, clock.CurrentTime, reset_token_id="rt-blocked"
    )

    response_inactive = service.confirm_password_reset(raw_inactive, "NovaSenha@123")
    response_blocked = service.confirm_password_reset(raw_blocked, "NovaSenha@123")

    assert response_inactive["success"] is False
    assert response_inactive["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE
    assert response_blocked["success"] is False
    assert response_blocked["error"]["code"] == AUTH_PASSWORD_RESET_FAILED_CODE


def test_FalhaDeAuditoriaNaoDerrubaFluxoDeSucesso() -> None:
    service, user_repo, reset_repo, _, _, clock, user = _build_service(
        AuditRepositoryInstance=FailingAuditRepository(),
    )
    raw_token, _ = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)

    response = service.confirm_password_reset(raw_token, "NovaSenha@123")

    assert response["success"] is True
    updated_user = user_repo.get_by_id(user.user_id)
    assert updated_user is not None
    assert PasswordService().verify_password("NovaSenha@123", updated_user.password_hash)


def test_AuditoriaNaoContemSenhaPasswordHashTokenBrutoNemTokenHash() -> None:
    service, _, reset_repo, _, _, clock, user = _build_service()
    raw_token, token_hash = _issue_active_reset_token(reset_repo, user.user_id, clock.CurrentTime)
    audit_repo = InMemoryAuditRepository()
    service._audit_repository = audit_repo

    service.confirm_password_reset(raw_token, "NovaSenha@123")

    serialized = repr([event.metadata for event in audit_repo.list_events()])
    assert raw_token not in serialized
    assert token_hash not in serialized
    assert "NovaSenha@123" not in serialized
    assert "password_hash" not in serialized


def _build_service(
    *,
    Users: tuple[User, ...] | None = None,
    AuditRepositoryInstance: InMemoryAuditRepository | FailingAuditRepository | None = None,
) -> tuple[
    AuthService,
    InMemoryUserRepository,
    InMemoryPasswordResetTokenRepository,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    MutableClock,
    User,
]:
    settings = AuthSettings()
    user = _create_user()
    users = Users or (user,)
    user_repo = InMemoryUserRepository(users)
    reset_repo = InMemoryPasswordResetTokenRepository()
    session_repo = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_repo = InMemoryRefreshTokenRepository()
    audit_repo = AuditRepositoryInstance or InMemoryAuditRepository()
    clock = MutableClock(datetime(2026, 6, 4, 10, 0, tzinfo=UTC))
    service = AuthService(
        user_repo,
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
        password_reset_token_repository=reset_repo,
        session_repository=session_repo,
        refresh_token_repository=refresh_repo,
        session_refresh_unit=build_session_refresh_unit(session_repo, refresh_repo, clock=clock),
        audit_repository=audit_repo,
        clock=clock,
    )
    return service, user_repo, reset_repo, session_repo, refresh_repo, clock, user


def _create_user(
    *,
    UserId: str = "user-001",
    Status: UserStatus = UserStatus.ACTIVE,
) -> User:
    return User(
        user_id=UserId,
        email=f"{UserId}@example.com",
        password_hash=PasswordService().hash_password("senha-original"),
        status=Status,
        roles=("OPERADOR",),
    )


def _issue_active_reset_token(
    repo: InMemoryPasswordResetTokenRepository,
    user_id: str,
    _now: datetime,
    *,
    reset_token_id: str = "rt-001",
) -> tuple[str, str]:
    from datetime import UTC as _UTC
    from datetime import datetime as _dt

    raw_token = f"raw-token-{reset_token_id}"
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    token = PasswordResetToken.create(
        reset_token_id=reset_token_id,
        user_id=user_id,
        token_hash=token_hash,
        requested_at=_dt.now(_UTC),
        reset_token_ttl_seconds=3600,
    )
    repo.save(token)
    return raw_token, token_hash
