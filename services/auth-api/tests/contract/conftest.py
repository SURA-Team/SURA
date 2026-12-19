from __future__ import annotations

import io
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

pytest.importorskip("fastapi.testclient")

from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.audit_repository import AuditRepository
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.temporary_password import (
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.domain.user import User, UserCredential, UserStatus
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryCredentialRepository,
    InMemoryDeviceRepository,
    InMemoryPasswordCodeFailureCounter,
    InMemoryPasswordResetRequestRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    StdoutAuditRepository,
    build_session_refresh_unit,
)
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)
from auth_api.main import app
from auth_api.settings import AuthSettings


@dataclass
class ContractUserRepository:
    UserByEmail: dict[str, User] = field(default_factory=dict)
    UserById: dict[str, User] = field(default_factory=dict)

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        return self.UserByEmail.get(email)

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None:
        return self.UserById.get(user_id)

    def save(self, user: User) -> None:
        normalized = user.email.strip().lower()
        self.UserByEmail[normalized] = user
        self.UserById[user.user_id] = user


@dataclass
class ContractPasswordService:
    VerificationResult: bool = True
    VerificationCalls: int = 0

    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        del plain_password, stored_password_hash

        self.VerificationCalls += 1

        return self.VerificationResult

    def hash_password(self, plain_password: str) -> str:
        del plain_password

        return "hashed-by-contract-password-service"


@dataclass
class ContractClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


@dataclass
class ContractPasswordResetEmail:
    Email: str
    Code: str
    ExpiresAt: datetime


@dataclass
class ContractPasswordResetEmailSender:
    Emails: list[ContractPasswordResetEmail] = field(default_factory=list)

    def send_password_reset_code(
        self,
        *,
        email: str,
        code: str,
        expires_at: datetime,
    ) -> None:
        self.Emails.append(
            ContractPasswordResetEmail(
                Email=email,
                Code=code,
                ExpiresAt=expires_at,
            )
        )


@dataclass
class ContractLoginLockoutNotice:
    Email: str
    BlockedUntil: datetime


@dataclass
class ContractLoginLockoutEmailSender:
    """Remetente falso do aviso de bloqueio (SPEC-003); `Failure` simula o SMTP fora."""

    Notices: list[ContractLoginLockoutNotice] = field(default_factory=list)
    Failure: Exception | None = None

    def send_login_lockout_notice(self, *, email: str, blocked_until: datetime) -> None:
        if self.Failure is not None:
            raise self.Failure

        self.Notices.append(ContractLoginLockoutNotice(Email=email, BlockedUntil=blocked_until))


@dataclass
class AuthHttpContext:
    Client: TestClient
    User: User
    TokenService: JwtTokenService
    SessionRepository: InMemorySessionRepository
    RefreshTokenRepository: InMemoryRefreshTokenRepository
    DeviceRepository: InMemoryDeviceRepository
    PasswordResetRequestRepository: InMemoryPasswordResetRequestRepository
    PasswordCodeFailureCounter: InMemoryPasswordCodeFailureCounter
    PasswordResetEmailSender: ContractPasswordResetEmailSender
    AuditRepository: InMemoryAuditRepository
    RateLimiter: InMemoryRateLimiter
    Clock: ContractClock
    PasswordService: ContractPasswordService
    # So no contexto com o bloqueio por identidade (SPEC-003).
    LoginLockout: Any = None
    LoginLockoutEmailSender: ContractLoginLockoutEmailSender | None = None

    def request_reset_code(self) -> str:
        """Etapa 1 (`forgotPassword`): devolve o codigo capturado no e-mail."""

        response = self.Client.post(
            "/api/v1/auth/password/forgot",
            json={"email": self.User.email},
        )

        assert response.status_code == 200

        return self.PasswordResetEmailSender.Emails[-1].Code

    def obtain_reset_token(self) -> str:
        """Etapas 1 e 2 (`forgotPassword` e `verifyPasswordCode`): devolve o `resetToken`."""

        code = self.request_reset_code()
        response = self.Client.post(
            "/api/v1/auth/password/verify-code",
            json={"email": self.User.email, "code": code},
        )

        assert response.status_code == 200

        return response.json()["data"]["resetToken"]

    def login(
        self,
        *,
        email: str | None = None,
        password: str = "senha-segura",
        device_identifier: str = "dispositivo-teste",
    ) -> dict[str, Any]:
        response = self.Client.post(
            "/api/v1/auth/login",
            json={
                "email": email or self.User.email,
                "password": password,
                "deviceIdentifier": device_identifier,
            },
        )

        assert response.status_code == 200

        body = response.json()
        assert body["success"] is True

        return body["data"]


@pytest.fixture
def auth_http_context() -> AuthHttpContext:
    try:
        yield _build_auth_http_context()
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth_http_request_scoped_context() -> AuthHttpContext:
    try:
        yield _build_auth_http_context(service_per_request=True)
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth_http_request_scoped_context_without_roles() -> AuthHttpContext:
    try:
        yield _build_auth_http_context(
            user_roles=(),
            service_per_request=True,
        )
    finally:
        app.dependency_overrides.clear()


@pytest.fixture
def auth_http_stdout_audit_context() -> tuple[AuthHttpContext, io.StringIO]:
    # TASK-AUTH-034: auditoria emitida em JSON numa saida capturada pelo teste.
    stream = io.StringIO()
    audit_repository = StdoutAuditRepository(env="test", stream=stream)
    try:
        yield _build_auth_http_context(audit_repository=audit_repository), stream
    finally:
        audit_repository.close()
        app.dependency_overrides.clear()


@pytest.fixture
def auth_http_lockout_context() -> AuthHttpContext:
    """Contexto com o bloqueio por identidade em memoria e um remetente falso do aviso.

    O limite por rota do login sobe para nao interferir nas sequencias de tentativas.
    """

    try:
        yield _build_auth_http_context(with_login_lockout=True)
    finally:
        app.dependency_overrides.clear()


def _build_auth_http_context(
    *,
    user_roles: tuple[str, ...] = ("operador",),
    service_per_request: bool = False,
    audit_repository: AuditRepository | None = None,
    with_login_lockout: bool = False,
) -> AuthHttpContext:
    settings = AuthSettings()
    user = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash="hashed-password",
        status=UserStatus.ACTIVE,
        roles=user_roles,
    )
    clock = ContractClock(datetime.now(UTC))
    password_service = ContractPasswordService()
    session_repository = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_token_repository = InMemoryRefreshTokenRepository()
    device_repository = InMemoryDeviceRepository()
    password_reset_request_repository = InMemoryPasswordResetRequestRepository()
    password_code_failure_counter = InMemoryPasswordCodeFailureCounter(clock=clock)
    password_reset_email_sender = ContractPasswordResetEmailSender()
    audit_repository = audit_repository or InMemoryAuditRepository()
    rate_limiter = InMemoryRateLimiter()
    login_lockout = None
    login_lockout_email_sender = None
    extra_users: tuple[User, ...] = ()

    if with_login_lockout:
        settings = replace(settings, login_rate_limit_max_requests=1_000)
        login_lockout = InMemoryLoginLockout(
            max_failures=settings.login_lockout_max_failures,
            duration_seconds=settings.login_lockout_duration_seconds,
            failure_window_seconds=settings.login_lockout_failure_window_seconds,
            notice_interval_seconds=settings.login_lockout_notice_interval_seconds,
            clock=clock,
        )
        login_lockout_email_sender = ContractLoginLockoutEmailSender()
        extra_users = (
            User(
                user_id="user-inativo",
                email="inativo@example.com",
                password_hash="hashed-password",
                status=UserStatus.INACTIVE,
                roles=user_roles,
            ),
            # Convite expirado ou cancelado: situacao que nao inicia sessao (RN-AUTH-01).
            User(
                user_id="user-convite-expirado",
                email="convite-expirado@example.com",
                password_hash="hashed-password",
                status=UserStatus.BLOCKED,
                roles=user_roles,
            ),
        )

    users = (user, *extra_users)
    token_service = JwtTokenService(
        settings=settings,
        refresh_token_repository=refresh_token_repository,
    )

    def build_auth_service() -> AuthService:
        request_token_service = JwtTokenService(
            settings=settings,
            refresh_token_repository=refresh_token_repository,
        )

        return AuthService(
            ContractUserRepository(
                UserByEmail={item.email: item for item in users},
                UserById={item.user_id: item for item in users},
            ),
            password_service,
            request_token_service,
            settings=settings,
            session_repository=session_repository,
            refresh_token_repository=refresh_token_repository,
            session_refresh_unit=build_session_refresh_unit(session_repository, refresh_token_repository, clock=clock),
            device_repository=device_repository,
            password_reset_request_repository=password_reset_request_repository,
            password_reset_email_sender=password_reset_email_sender,
            audit_repository=audit_repository,
            clock=clock,
            password_code_failure_counter=password_code_failure_counter,
            login_lockout=login_lockout,
            login_lockout_email_sender=login_lockout_email_sender,
        )

    if service_per_request:
        app.dependency_overrides[get_auth_service] = build_auth_service
    else:
        auth_service = build_auth_service()
        app.dependency_overrides[get_auth_service] = lambda: auth_service

    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter

    return AuthHttpContext(
        Client=TestClient(app),
        User=user,
        TokenService=token_service,
        SessionRepository=session_repository,
        RefreshTokenRepository=refresh_token_repository,
        DeviceRepository=device_repository,
        PasswordResetRequestRepository=password_reset_request_repository,
        PasswordCodeFailureCounter=password_code_failure_counter,
        PasswordResetEmailSender=password_reset_email_sender,
        AuditRepository=audit_repository,
        RateLimiter=rate_limiter,
        Clock=clock,
        PasswordService=password_service,
        LoginLockout=login_lockout,
        LoginLockoutEmailSender=login_lockout_email_sender,
    )


@dataclass
class ReactivatedHttpContext:
    """Fabio depois da reativacao (SPEC-016): `active`, sem a senha definitiva e com a temporaria."""

    Client: TestClient
    Directory: InMemoryUserDirectory
    Clock: ContractClock
    PasswordResetEmailSender: ContractPasswordResetEmailSender
    Credentials: InMemoryCredentialRepository
    UserId: str = "user-fabio"
    Email: str = "fabio@example.com"
    OldPassword: str = "Definitiva#2026"
    TemporaryPassword: str = "Kmpt-4829"

    def set_status(self, status: str) -> None:
        self.Directory.put(UserIdentity(self.UserId, self.Email, status))

    def set_definitive_password(self, password: str) -> None:
        self.Credentials.save(
            UserCredential(self.UserId, PasswordService().hash_password(password), ("governanca",))
        )

    def expire_temporary_password(self) -> None:
        self.Clock.CurrentTime += timedelta(hours=24)

    def login(self, password: str):
        return self.Client.post(
            "/api/v1/auth/login",
            json={"email": self.Email, "password": password, "deviceIdentifier": "celular-1"},
        )

    def forgot(self, email: str | None = None):
        return self.Client.post(
            "/api/v1/auth/password/forgot", json={"email": email or self.Email}
        )

    def verify(self, code: str, email: str | None = None):
        return self.Client.post(
            "/api/v1/auth/password/verify-code",
            json={"email": email or self.Email, "code": code},
        )

    def reset(self, reset_token: str, new_password: str):
        return self.Client.post(
            "/api/v1/auth/password/reset",
            json={"resetToken": reset_token, "newPassword": new_password},
        )

    def obtain_reset_token(self) -> str:
        assert self.forgot().status_code == 200
        response = self.verify(self.PasswordResetEmailSender.Emails[-1].Code)
        assert response.status_code == 200
        return response.json()["data"]["resetToken"]


@pytest.fixture
def reactivated_http_context() -> ReactivatedHttpContext:
    settings = AuthSettings(sura_env="test")
    clock = ContractClock(datetime.now(UTC))
    password_service = PasswordService()
    directory = InMemoryUserDirectory()
    credentials = InMemoryCredentialRepository()
    temporary_passwords = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = ContractPasswordResetEmailSender()
    context = ReactivatedHttpContext(TestClient(app), directory, clock, sender, credentials)
    context.set_status("active")
    context.set_definitive_password(context.OldPassword)
    temporary_passwords.issue(
        TemporaryPassword.issue(
            temporary_password_id="tp-1",
            user_id=context.UserId,
            password_hash=password_service.hash_password(context.TemporaryPassword),
            idempotency_key="reativacao-1",
            issued_at=clock.CurrentTime,
        ),
        before_commit=lambda: None,
        purpose=TemporaryPasswordPurpose.REACTIVATION,
    )
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        password_reset_email_sender=sender,
        audit_repository=InMemoryAuditRepository(),
        clock=clock,
        temporary_password_repository=temporary_passwords,
        password_code_failure_counter=InMemoryPasswordCodeFailureCounter(clock=clock),
    )
    # A mesma instancia em todas as requisicoes do teste, para o intervalo de reenvio valer.
    rate_limiter = InMemoryRateLimiter()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter

    try:
        yield context
    finally:
        app.dependency_overrides.clear()
