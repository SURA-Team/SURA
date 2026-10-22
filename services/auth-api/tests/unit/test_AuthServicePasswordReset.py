from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from auth_api.application.auth_service import AUTH_PASSWORD_FORGOT_MESSAGE, AuthService
from auth_api.application.password_service import PasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.password_reset_token import (
    PasswordResetToken,
    PasswordResetTokenStatus,
)
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryPasswordResetTokenRepository,
)
from auth_api.settings import AuthSettings


@dataclass
class PasswordResetUserRepository:
    UsersByEmail: dict[str, User] = field(default_factory=dict)

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        return self.UsersByEmail.get(email)


@dataclass
class CapturedPasswordResetEmail:
    Email: str
    RawToken: str
    ExpiresAt: datetime


@dataclass
class CapturingPasswordResetEmailSender:
    Emails: list[CapturedPasswordResetEmail] = field(default_factory=list)

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        self.Emails.append(
            CapturedPasswordResetEmail(
                Email=email,
                RawToken=raw_token,
                ExpiresAt=expires_at,
            )
        )


@dataclass
class FailingPasswordResetEmailSender:
    Emails: list[CapturedPasswordResetEmail] = field(default_factory=list)

    def send_password_reset_email(
        self,
        *,
        email: str,
        raw_token: str,
        expires_at: datetime,
    ) -> None:
        self.Emails.append(
            CapturedPasswordResetEmail(
                Email=email,
                RawToken=raw_token,
                ExpiresAt=expires_at,
            )
        )

        raise RuntimeError("smtp indisponivel em teste")


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


class FailingAuditRepository:
    def record(self, event: AuditEvent) -> None:
        del event

        raise RuntimeError("audit unavailable")


def test_RequestPasswordResetComEmailExistenteCriaTokenHashENotificaTokenBruto() -> None:
    auth_service, reset_repository, audit_repository, email_sender, clock, user = _build_service()

    response = auth_service.request_password_reset(user.email)
    raw_token = email_sender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_token = reset_repository.find_by_hash(token_hash)

    assert response["success"] is True
    assert response["data"]["message"] == AUTH_PASSWORD_FORGOT_MESSAGE
    assert len(email_sender.Emails) == 1
    assert email_sender.Emails[0].Email == user.email
    assert reset_token is not None
    assert reset_token.user_id == user.user_id
    assert reset_token.token_hash == token_hash
    assert reset_token.status == PasswordResetTokenStatus.ACTIVE
    assert reset_token.requested_at == clock.CurrentTime
    assert reset_token.expires_at == clock.CurrentTime + timedelta(seconds=1800)
    assert reset_repository.find_by_hash(raw_token) is None
    assert raw_token not in repr(reset_token)
    assert token_hash not in repr(reset_token)

    event_types = [event.event_type for event in audit_repository.list_events()]

    assert AuditEventType.PASSWORD_RESET_REQUESTED in event_types
    assert AuditEventType.PASSWORD_RESET_TOKEN_CREATED in event_types


def test_RequestPasswordResetComEmailInexistenteRetornaSucessoGenericoSemCriarToken() -> None:
    auth_service, reset_repository, audit_repository, email_sender, _, _ = _build_service()

    response = auth_service.request_password_reset("nao-existe@example.com")

    assert response["success"] is True
    assert response["data"]["message"] == AUTH_PASSWORD_FORGOT_MESSAGE
    assert reset_repository.find_active_by_user("user-001") == []
    assert email_sender.Emails == []

    event_types = [event.event_type for event in audit_repository.list_events()]

    assert AuditEventType.PASSWORD_RESET_REQUESTED in event_types
    assert AuditEventType.PASSWORD_RESET_REQUEST_DENIED in event_types


def test_RequestPasswordResetComUsuarioInativoOuBloqueadoNaoRevelaInformacao() -> None:
    inactive_user = _create_user(UserId="inactive", Email="inactive@example.com", Status=UserStatus.INACTIVE)
    blocked_user = _create_user(UserId="blocked", Email="blocked@example.com", Status=UserStatus.BLOCKED)
    auth_service, reset_repository, _, email_sender, _, _ = _build_service(
        Users=(inactive_user, blocked_user),
    )

    inactive_response = auth_service.request_password_reset(inactive_user.email)
    blocked_response = auth_service.request_password_reset(blocked_user.email)

    assert inactive_response["success"] is True
    assert blocked_response["success"] is True
    assert inactive_response["data"] == blocked_response["data"]
    assert reset_repository.find_active_by_user(inactive_user.user_id) == []
    assert reset_repository.find_active_by_user(blocked_user.user_id) == []
    assert email_sender.Emails == []


def test_RequestPasswordResetRevogaTokensAtivosAnterioresDoUsuario() -> None:
    auth_service, reset_repository, _, email_sender, clock, user = _build_service()
    old_token = PasswordResetToken.create(
        reset_token_id="old-reset",
        user_id=user.user_id,
        token_hash="old-hash",
        requested_at=clock.CurrentTime - timedelta(minutes=5),
        reset_token_ttl_seconds=1800,
    )
    reset_repository.save(old_token)

    response = auth_service.request_password_reset(user.email)
    old_token_after = reset_repository.find_by_hash("old-hash")
    new_token_hash = hashlib.sha256(email_sender.Emails[0].RawToken.encode("utf-8")).hexdigest()
    new_token = reset_repository.find_by_hash(new_token_hash)

    assert response["success"] is True
    assert old_token_after is not None
    assert old_token_after.status == PasswordResetTokenStatus.REVOKED
    assert old_token_after.revoked_at == clock.CurrentTime
    assert new_token is not None
    assert new_token.status == PasswordResetTokenStatus.ACTIVE


def test_RequestPasswordResetUsaTtlConfigurado() -> None:
    auth_service, reset_repository, _, email_sender, clock, user = _build_service(
        Settings=AuthSettings(password_reset_token_ttl_seconds=600),
    )

    auth_service.request_password_reset(user.email)

    token_hash = hashlib.sha256(email_sender.Emails[0].RawToken.encode("utf-8")).hexdigest()
    reset_token = reset_repository.find_by_hash(token_hash)

    assert reset_token is not None
    assert reset_token.expires_at == clock.CurrentTime + timedelta(seconds=600)


def test_AuditoriaNaoContemTokenBrutoNemTokenHash() -> None:
    auth_service, _, audit_repository, email_sender, _, user = _build_service()

    auth_service.request_password_reset(user.email)

    raw_token = email_sender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    serialized_metadata = repr([event.metadata for event in audit_repository.list_events()])
    serialized_events = repr(audit_repository.list_events())

    assert raw_token not in serialized_metadata
    assert token_hash not in serialized_metadata
    assert raw_token not in serialized_events
    assert token_hash not in serialized_events
    assert "password_hash" not in serialized_metadata


def test_FalhaNoEnvioDoEmailRevogaTokenCriadoEMantemRespostaPublicaGenerica() -> None:
    failing_sender = FailingPasswordResetEmailSender()
    auth_service, reset_repository, audit_repository, _, clock, user = _build_service(
        EmailSenderInstance=failing_sender,
    )

    response = auth_service.request_password_reset(user.email)

    assert response["success"] is True
    assert response["data"]["message"] == AUTH_PASSWORD_FORGOT_MESSAGE
    assert len(failing_sender.Emails) == 1

    raw_token = failing_sender.Emails[0].RawToken
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    reset_token = reset_repository.find_by_hash(token_hash)

    assert reset_token is not None
    assert reset_token.status == PasswordResetTokenStatus.REVOKED
    assert reset_token.revoked_at == clock.CurrentTime
    assert reset_repository.find_active_by_hash(token_hash) is None
    assert reset_repository.find_active_by_user(user.user_id) == []

    event_types = [event.event_type for event in audit_repository.list_events()]
    serialized_metadata = repr([event.metadata for event in audit_repository.list_events()])
    serialized_events = repr(audit_repository.list_events())

    assert AuditEventType.PASSWORD_RESET_REQUEST_DENIED in event_types
    assert AuditEventType.PASSWORD_RESET_TOKEN_CREATED not in event_types
    assert raw_token not in serialized_metadata
    assert token_hash not in serialized_metadata
    assert raw_token not in serialized_events
    assert token_hash not in serialized_events
    assert "password_hash" not in serialized_metadata


def test_FalhaNoRepositorioDeAuditoriaNaoDerrubaSolicitacao() -> None:
    auth_service, _, _, email_sender, _, user = _build_service(
        AuditRepositoryInstance=FailingAuditRepository(),
    )

    response = auth_service.request_password_reset(user.email)

    assert response["success"] is True
    assert len(email_sender.Emails) == 1


def _build_service(
    *,
    Users: tuple[User, ...] | None = None,
    Settings: AuthSettings | None = None,
    AuditRepositoryInstance: InMemoryAuditRepository | FailingAuditRepository | None = None,
    EmailSenderInstance: CapturingPasswordResetEmailSender | FailingPasswordResetEmailSender | None = None,
) -> tuple[
    AuthService,
    InMemoryPasswordResetTokenRepository,
    InMemoryAuditRepository | FailingAuditRepository,
    CapturingPasswordResetEmailSender | FailingPasswordResetEmailSender,
    MutableClock,
    User,
]:
    settings = Settings or AuthSettings()
    user = _create_user()
    users = Users or (user,)
    reset_repository = InMemoryPasswordResetTokenRepository()
    audit_repository = AuditRepositoryInstance or InMemoryAuditRepository()
    email_sender = EmailSenderInstance or CapturingPasswordResetEmailSender()
    clock = MutableClock(datetime(2026, 6, 4, 10, 0, tzinfo=UTC))
    auth_service = AuthService(
        PasswordResetUserRepository(UsersByEmail={item.email: item for item in users}),
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
        password_reset_token_repository=reset_repository,
        password_reset_email_sender=email_sender,
        audit_repository=audit_repository,
        clock=clock,
    )

    return auth_service, reset_repository, audit_repository, email_sender, clock, user


def _create_user(
    *,
    UserId: str = "user-001",
    Email: str = "alice@example.com",
    Status: UserStatus = UserStatus.ACTIVE,
) -> User:
    return User(
        user_id=UserId,
        email=Email,
        password_hash="hashed-password",
        status=Status,
        roles=("operador",),
    )
