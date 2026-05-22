from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.auth_service import AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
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


class FailingAuditRepository:
    def record(self, event: AuditEvent) -> None:
        del event

        raise RuntimeError("audit unavailable")


def CriarUsuario(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
    Status: UserStatus = UserStatus.ACTIVE,
    Roles: tuple[str, ...] = ("OPERADOR",),
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        status=Status,
        roles=Roles,
    )


def CriarAuthService(
    *,
    Usuario: User | None = None,
    PasswordServiceInstance: CapturingPasswordService | None = None,
    AuditRepositoryInstance: InMemoryAuditRepository | FailingAuditRepository | None = None,
) -> tuple[
    AuthService,
    JwtTokenService,
    InMemorySessionRepository,
    InMemoryRefreshTokenRepository,
    InMemoryAuditRepository | FailingAuditRepository,
    MutableClock,
    User,
]:
    settings = AuthSettings()
    usuario = Usuario or CriarUsuario()
    relogio = MutableClock(datetime(2026, 5, 9, 15, 0, tzinfo=UTC))
    session_repository = InMemorySessionRepository(
        activity_prompt_after_seconds=settings.session_activity_prompt_after_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    audit_repository = AuditRepositoryInstance or InMemoryAuditRepository()
    token_service = JwtTokenService(settings=settings)
    auth_service = AuthService(
        CapturingUserRepository(UserByEmail={usuario.email: usuario}),
        PasswordServiceInstance or CapturingPasswordService(),
        token_service,
        settings=settings,
        session_repository=session_repository,
        refresh_token_repository=refresh_token_repository,
        audit_repository=audit_repository,
        clock=relogio,
    )

    return (
        auth_service,
        token_service,
        session_repository,
        refresh_token_repository,
        audit_repository,
        relogio,
        usuario,
    )


def LoginValido(AuthServiceInstance: AuthService, Usuario: User) -> dict[str, Any]:
    response = AuthServiceInstance.login(Usuario.email, "senha-segura")

    assert response["success"] is True

    return response["data"]


def Eventos(AuditRepositoryInstance: InMemoryAuditRepository) -> list[AuditEvent]:
    return AuditRepositoryInstance.list_events()


def Tipos(EventosRegistrados: list[AuditEvent]) -> list[AuditEventType]:
    return [event.event_type for event in EventosRegistrados]


def BuscarRegistroRefresh(
    RefreshTokenRepositoryInstance: InMemoryRefreshTokenRepository,
    TokenServiceInstance: JwtTokenService,
    RefreshToken: str,
):
    registro = RefreshTokenRepositoryInstance.find_by_hash(
        TokenServiceInstance.hash_refresh_token(RefreshToken)
    )

    assert registro is not None

    return registro


def test_LoginBemSucedidoEmiteLoginSucceededESessionCreated() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService()

    login_data = LoginValido(auth_service, usuario)
    eventos = Eventos(audit_repository)
    tipos = Tipos(eventos)

    assert login_data["access_token"]
    assert AuditEventType.LOGIN_SUCCEEDED in tipos
    assert AuditEventType.SESSION_CREATED in tipos
    assert all(event.user_id == usuario.user_id for event in eventos)


def test_LoginFalhoEmiteLoginFailedSemRevelarUsuarioOuSenha() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService(
        PasswordServiceInstance=CapturingPasswordService(VerificationResult=False),
    )

    response = auth_service.login(usuario.email, "senha-segura")
    eventos = Eventos(audit_repository)

    assert response["success"] is False
    assert Tipos(eventos) == [AuditEventType.LOGIN_FAILED]
    assert eventos[0].user_id is None
    assert "senha-segura" not in repr(eventos)
    assert usuario.password_hash not in repr(eventos)


def test_RefreshBemSucedidoEmiteRefreshSucceededERotated() -> None:
    auth_service, _, _, _, audit_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is True

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.TOKEN_REFRESH_SUCCEEDED in tipos
    assert AuditEventType.REFRESH_TOKEN_ROTATED in tipos


def test_RefreshNegadoPorSessaoExpiradaEmiteDeniedESessionExpired() -> None:
    auth_service, _, _, _, audit_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(seconds=3601)

    response = auth_service.refresh(login_data["refresh_token"])

    assert response["success"] is False

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.TOKEN_REFRESH_DENIED in tipos
    assert AuditEventType.SESSION_EXPIRED in tipos


def test_ReuseDeRefreshTokenEmiteReuseDetectedESessionCompromised() -> None:
    auth_service, _, session_repository, _, audit_repository, relogio, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)

    primeiro_refresh = auth_service.refresh(login_data["refresh_token"])

    assert primeiro_refresh["success"] is True

    relogio.CurrentTime += timedelta(minutes=1)

    segundo_refresh = auth_service.refresh(login_data["refresh_token"])
    eventos = Eventos(audit_repository)
    tipos = Tipos(eventos)
    evento_reuse = next(
        event
        for event in eventos
        if event.event_type == AuditEventType.REFRESH_TOKEN_REUSE_DETECTED
    )
    session = session_repository.get_by_id(evento_reuse.session_id or "")

    assert segundo_refresh["success"] is False
    assert AuditEventType.REFRESH_TOKEN_REUSE_DETECTED in tipos
    assert AuditEventType.SESSION_COMPROMISED in tipos
    assert session is not None
    assert session.status == SessionStatus.COMPROMISED


def test_ConfirmacaoDeAtividadeEmiteSessionActivityConfirmed() -> None:
    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    relogio.CurrentTime += timedelta(minutes=50)

    response = auth_service.confirm_activity(
        refresh_record.session_id,
        user_id=refresh_record.user_id,
    )

    assert response["success"] is True
    assert AuditEventType.SESSION_ACTIVITY_CONFIRMED in Tipos(Eventos(audit_repository))


def test_LogoutEmiteLogoutSucceededESessionLoggedOut() -> None:
    auth_service, _, _, _, audit_repository, _, usuario = CriarAuthService()
    login_data = LoginValido(auth_service, usuario)
    contexto = auth_service.get_authenticated_context(login_data["access_token"])

    assert contexto is not None

    response = auth_service.logout(contexto)

    assert response["success"] is True

    tipos = Tipos(Eventos(audit_repository))

    assert AuditEventType.LOGOUT_SUCCEEDED in tipos
    assert AuditEventType.SESSION_LOGGED_OUT in tipos


def test_EventosNaoContemTokensHashesOuCredenciais() -> None:
    auth_service, token_service, _, refresh_repository, audit_repository, relogio, usuario = (
        CriarAuthService()
    )
    login_data = LoginValido(auth_service, usuario)
    refresh_record = BuscarRegistroRefresh(
        refresh_repository,
        token_service,
        login_data["refresh_token"],
    )
    relogio.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_service.refresh(login_data["refresh_token"])

    assert refresh_response["success"] is True

    contexto = auth_service.get_authenticated_context(refresh_response["data"]["access_token"])

    assert contexto is not None
    assert auth_service.logout(contexto)["success"] is True

    serialized_events = repr(Eventos(audit_repository))

    assert login_data["access_token"] not in serialized_events
    assert login_data["refresh_token"] not in serialized_events
    assert refresh_response["data"]["access_token"] not in serialized_events
    assert refresh_response["data"]["refresh_token"] not in serialized_events
    assert refresh_record.token_hash not in serialized_events
    assert "senha-segura" not in serialized_events
    assert usuario.password_hash not in serialized_events


def test_FalhaNoRepositorioDeAuditoriaNaoQuebraLoginRefreshOuLogout() -> None:
    failing_audit_repository = FailingAuditRepository()
    auth_service, _, _, _, _, relogio, usuario = CriarAuthService(
        AuditRepositoryInstance=failing_audit_repository,
    )

    login_data = LoginValido(auth_service, usuario)
    relogio.CurrentTime += timedelta(minutes=10)
    refresh_response = auth_service.refresh(login_data["refresh_token"])
    contexto = auth_service.get_authenticated_context(refresh_response["data"]["access_token"])

    assert refresh_response["success"] is True
    assert contexto is not None
    assert auth_service.logout(contexto)["success"] is True

