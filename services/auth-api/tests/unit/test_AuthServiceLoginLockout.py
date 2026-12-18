"""Caso de uso do login com o bloqueio por identidade (SPEC-003, US1, T008).

So a recusa da credencial (`AUTH_LOGIN_FAILED`) conta (R3); a senha temporaria vencida
e as dependencias indisponiveis devolvem a reserva (R2). Auditoria de RN-AUTH-16 a 18.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.application.auth_service import AuthService
from auth_api.application.ports.authorization import (
    AuthorizationUnavailableError,
    UserAuthorization,
)
from auth_api.application.ports.user_directory import UserDirectoryUnavailableError
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.temporary_password import TemporaryPassword
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import InMemoryAuditRepository
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)
from auth_api.settings import AuthSettings

AGORA = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
ALICE = "alice@example.com"
INATIVO = "inativo@example.com"
CONVIDADO = "convidado@example.com"
INEXISTENTE = "nao-existe@example.com"
SENHA = "senha-correta"
SENHA_TEMPORARIA = "senha-temporaria"


class Clock:
    def __init__(self) -> None:
        self.now = AGORA

    def __call__(self) -> datetime:
        return self.now


class FakePasswordService:
    def verify_password(self, plain_password: str, stored_password_hash: str | None) -> bool:
        return stored_password_hash == f"hash:{plain_password}"

    def hash_password(self, plain_password: str) -> str:
        return f"hash:{plain_password}"


class UserRepository:
    def __init__(self, users: list[User]) -> None:
        self.users = {user.email: user for user in users}
        self.failure: Exception | None = None

    def get_by_email(self, email: str, *, correlation_id: str | None = None) -> User | None:
        if self.failure is not None:
            raise self.failure

        return self.users.get(email)

    def get_by_id(self, user_id: str, *, correlation_id: str | None = None) -> User | None:
        return next((user for user in self.users.values() if user.user_id == user_id), None)

    def save(self, user: User) -> None:
        self.users[user.email] = user


class RolesResolver:
    def __init__(self) -> None:
        self.failure: Exception | None = None

    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        if self.failure is not None:
            raise self.failure

        return UserAuthorization(user_id=user_id, roles=("operador",), permissions=())


class ExpiredTemporaryPasswords:
    def find_active(self, user_id: str) -> TemporaryPassword | None:
        if user_id != "user-convidado":
            return None

        return TemporaryPassword.issue(
            temporary_password_id="tmp-1",
            user_id=user_id,
            password_hash=f"hash:{SENHA_TEMPORARIA}",
            idempotency_key="chave-1",
            issued_at=AGORA - timedelta(days=2),
        )


class SpyLoginLockout(InMemoryLoginLockout):
    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.calls: list[str] = []

    def register_failure(self, fp, user_id):
        self.calls.append("register_failure")
        return super().register_failure(fp, user_id)

    def register_success(self, fp) -> None:
        self.calls.append("register_success")
        super().register_success(fp)

    def release(self, fp) -> None:
        self.calls.append("release")
        super().release(fp)


class Context:
    def __init__(self) -> None:
        settings = AuthSettings()
        self.clock = Clock()
        self.audit = InMemoryAuditRepository()
        self.users = UserRepository(
            [
                User("user-alice", ALICE, f"hash:{SENHA}", UserStatus.ACTIVE, ("operador",)),
                User("user-inativo", INATIVO, f"hash:{SENHA}", UserStatus.INACTIVE, ("operador",)),
                User("user-convidado", CONVIDADO, None, UserStatus.ACTIVE, ("operador",)),
            ]
        )
        self.roles = RolesResolver()
        self.lockout = SpyLoginLockout(
            max_failures=5,
            duration_seconds=300,
            failure_window_seconds=900,
            notice_interval_seconds=3600,
            clock=self.clock,
        )
        self.service = AuthService(
            self.users,
            FakePasswordService(),
            JwtTokenService(settings=settings),
            settings=settings,
            audit_repository=self.audit,
            clock=self.clock,
            roles_resolver=self.roles,
            temporary_password_repository=ExpiredTemporaryPasswords(),
            login_lockout=self.lockout,
        )

    def login(self, email: str, password: str = "senha-errada"):
        return self.service.login_with_lockout(email, password, correlation_id="corr-1")

    def events(self, event_type: AuditEventType) -> list:
        return [event for event in self.audit.list_events() if event.event_type == event_type]


@pytest.fixture
def ctx() -> Context:
    return Context()


@pytest.mark.parametrize(
    ("email", "password"),
    [(INEXISTENTE, SENHA), (INATIVO, SENHA), (ALICE, "senha-errada"), (ALICE, " ")],
)
def test_RecusaDaCredencialConta(ctx: Context, email: str, password: str) -> None:
    outcome = ctx.login(email, password)

    assert outcome.response["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert ctx.lockout.calls == ["register_failure"]


def test_CincoRecusasDeQualquerTipoBloqueiam(ctx: Context) -> None:
    for _ in range(5):
        ctx.login(INEXISTENTE, SENHA)

    outcome = ctx.login(INEXISTENTE, SENHA)

    assert outcome.response["error"]["code"] == "AUTH_RATE_LIMIT_EXCEEDED"
    assert outcome.retry_after_seconds == 300


def test_SenhaTemporariaVencidaDevolveAReserva(ctx: Context) -> None:
    outcome = ctx.login(CONVIDADO, SENHA_TEMPORARIA)

    assert outcome.response["error"]["code"] == "AUTH_TEMPORARY_PASSWORD_EXPIRED"
    assert ctx.lockout.calls == ["release"]


def test_ServicoDeUsuariosIndisponivelDevolveAReserva(ctx: Context) -> None:
    ctx.users.failure = UserDirectoryUnavailableError("fora em teste")

    with pytest.raises(UserDirectoryUnavailableError):
        ctx.login(ALICE, SENHA)

    assert ctx.lockout.calls == ["release"]


def test_PerfisIndisponiveisDevolvemAReserva(ctx: Context) -> None:
    ctx.roles.failure = AuthorizationUnavailableError("fora em teste")

    with pytest.raises(AuthorizationUnavailableError):
        ctx.login(ALICE, SENHA)

    assert ctx.lockout.calls == ["release"]


def test_SucessoZeraAContagem(ctx: Context) -> None:
    outcome = ctx.login(ALICE, SENHA)

    assert outcome.response["success"] is True
    assert ctx.lockout.calls == ["register_success"]


def test_QuintaFalhaGravaLoginBlockedComUserIdQuandoAIdentidadeExiste(ctx: Context) -> None:
    for _ in range(5):
        ctx.login(ALICE)

    (bloqueio,) = ctx.events(AuditEventType.LOGIN_BLOCKED)
    assert bloqueio.user_id == "user-alice"
    assert bloqueio.reason == "invalidAttempts"
    assert bloqueio.metadata["blockedUntil"] == (AGORA + timedelta(seconds=300)).isoformat()


def test_QuintaFalhaDeEmailInexistenteGravaLoginBlockedSemUserId(ctx: Context) -> None:
    for _ in range(5):
        ctx.login(INEXISTENTE)

    (bloqueio,) = ctx.events(AuditEventType.LOGIN_BLOCKED)
    assert bloqueio.user_id is None
    assert "blockedUntil" in bloqueio.metadata


def test_PrimeiraTentativaDepoisDoFimGravaLoginUnblockedExpired(ctx: Context) -> None:
    for _ in range(5):
        ctx.login(ALICE)
    ctx.clock.now += timedelta(seconds=301)

    ctx.login(ALICE, SENHA)
    ctx.login(ALICE, SENHA)

    (desbloqueio,) = ctx.events(AuditEventType.LOGIN_UNBLOCKED)
    assert desbloqueio.reason == "expired"
    assert desbloqueio.user_id == "user-alice"


def test_LoginFailedEmTodaRecusaEReasonBlockedNo429(ctx: Context) -> None:
    for _ in range(5):
        ctx.login(ALICE)

    ctx.login(ALICE, SENHA)

    falhas = ctx.events(AuditEventType.LOGIN_FAILED)
    assert len(falhas) == 6
    assert [falha.reason for falha in falhas[:5]] == ["authentication_failed"] * 5
    assert falhas[5].reason == "blocked"


def test_NenhumEventoLevaOEmail(ctx: Context) -> None:
    for email in (ALICE, INEXISTENTE):
        for _ in range(6):
            ctx.login(email)
    ctx.clock.now += timedelta(seconds=301)
    ctx.login(ALICE, SENHA)

    for event in ctx.audit.list_events():
        texto = str(asdict(event)).lower()
        assert ALICE not in texto
        assert INEXISTENTE not in texto
