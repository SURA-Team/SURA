"""Acesso do usuario reativado no AuthService (SPEC-016, cenario 1.4; ADR-056, itens 4 e 5)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.application.auth_service import (
    PASSWORD_CODE_INVALID_CODE,
    PASSWORD_RESET_TOKEN_INVALID_CODE,
    AuthService,
)
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_change_service import (
    PasswordChangeResult,
    PasswordChangeService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.temporary_password import (
    TemporaryPassword,
    TemporaryPasswordPurpose,
)
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryCredentialRepository,
    InMemoryPasswordChangeUnit,
    InMemoryPasswordResetRequestRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    build_session_refresh_unit,
)
from auth_api.settings import AuthSettings

START = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
USER_ID = "user-fabio"
EMAIL = "fabio@exemplo.com"
OLD_PASSWORD = "Definitiva#2026"
TEMPORARY = "Kmpt-4829"
NEW_PASSWORD = "NovaSenha@123"


@pytest.fixture(scope="module")
def hashes() -> dict[str, str]:
    service = PasswordService()
    return {password: service.hash_password(password) for password in (OLD_PASSWORD, TEMPORARY)}


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


@dataclass
class SpyResetSender:
    codes: list[str] = field(default_factory=list)

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        del email, expires_at
        self.codes.append(code)


@dataclass
class Harness:
    auth: AuthService
    change: PasswordChangeService
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    temporary: InMemoryTemporaryPasswordRepository
    reset_sender: SpyResetSender
    audit: InMemoryAuditRepository
    clock: Clock

    def set_status(self, status: str) -> None:
        self.directory.put(UserIdentity(USER_ID, EMAIL, status))

    def login(self, password: str):
        return self.auth.login(EMAIL, password, device_identifier="celular-1")

    def reset_token(self) -> str:
        self.auth.request_password_reset(EMAIL)
        response = self.auth.verify_password_code(EMAIL, self.reset_sender.codes[-1])
        assert response["success"] is True
        return response["data"]["reset_token"]


@pytest.fixture
def harness(hashes: dict[str, str]) -> Harness:
    """Fabio depois da reativacao: `active`, sem a definitiva e com a temporaria de 24 horas."""

    settings = AuthSettings(sura_env="test")
    clock = Clock()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")])
    credentials = InMemoryCredentialRepository(
        [UserCredential(USER_ID, hashes[OLD_PASSWORD], ("governanca",))]
    )
    temporary = InMemoryTemporaryPasswordRepository(credentials)
    temporary.issue(
        TemporaryPassword.issue(
            temporary_password_id="tp-1",
            user_id=USER_ID,
            password_hash=hashes[TEMPORARY],
            idempotency_key="reativacao-1",
            issued_at=START,
        ),
        before_commit=lambda: None,
        purpose=TemporaryPasswordPurpose.REACTIVATION,
    )
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    reset_sender = SpyResetSender()
    audit = InMemoryAuditRepository()
    auth = AuthService(
        DirectoryUserRepository(directory, credentials),
        PasswordService(),
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        password_reset_email_sender=reset_sender,
        audit_repository=audit,
        clock=clock,
        temporary_password_repository=temporary,
    )
    change = PasswordChangeService(
        repository=temporary,
        credentials=credentials,
        unit=InMemoryPasswordChangeUnit(temporary, sessions, refresh_tokens, clock=clock),
        password_service=PasswordService(),
        audit_repository=audit,
        clock=clock,
    )

    return Harness(auth, change, directory, credentials, temporary, reset_sender, audit, clock)


def test_SenhaAnteriorNaoEntra(harness: Harness) -> None:
    """Cenario 1.4: a senha de antes da inativacao recebe a resposta neutra."""
    assert harness.login(OLD_PASSWORD)["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_TemporariaAbreSessaoRestritaEATrocaALibera(harness: Harness) -> None:
    """Cenario 1.4: a troca e obrigatoria tambem para o `active`; depois dela, a sessao e livre."""
    login = harness.login(TEMPORARY)
    assert login["data"]["password_change_required"] is True
    context = harness.auth.get_authenticated_context(login["data"]["access_token"])
    assert context is not None and context.session.password_change_required is True

    result = harness.change.change(
        context, current_password=TEMPORARY, new_password=NEW_PASSWORD, correlation_id="corr-1"
    )

    assert result is PasswordChangeResult.CHANGED
    released = harness.auth.get_authenticated_context(login["data"]["access_token"])
    assert released is not None and released.session.password_change_required is False
    assert harness.login(TEMPORARY)["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert harness.login(NEW_PASSWORD)["data"]["password_change_required"] is False


def test_TemporariaVencidaECorretaTemRespostaPropria(harness: Harness) -> None:
    """Cenario 1.4: vencida, orienta a redefinicao; a senha errada continua neutra."""
    harness.clock.now = START + timedelta(hours=24)

    assert harness.login(TEMPORARY)["error"]["code"] == "AUTH_TEMPORARY_PASSWORD_EXPIRED"
    assert harness.login(OLD_PASSWORD)["error"]["code"] == "AUTH_LOGIN_FAILED"


@pytest.mark.parametrize("status", ["active", "registration_pending"])
def test_RedefinicaoFuncionaSemSenhaDefinitiva(harness: Harness, status: str) -> None:
    """Cenario 1.4: com a temporaria vencida, o reativado recupera o acesso pelo codigo."""
    harness.set_status(status)
    harness.clock.now = START + timedelta(hours=25)

    response = harness.auth.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    assert response["success"] is True
    assert harness.login(NEW_PASSWORD)["data"]["password_change_required"] is False


def test_RedefinicaoInvalidaATemporariaVigente(harness: Harness) -> None:
    """Cenario 1.4: depois da redefinicao, a temporaria ainda no prazo nao entra."""
    harness.auth.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    assert harness.temporary.find_active(USER_ID) is None
    old = harness.temporary.find_by_idempotency_key(USER_ID, "reativacao-1")
    assert old.invalidation_reason == "password_reset"
    assert harness.login(TEMPORARY)["error"]["code"] == "AUTH_LOGIN_FAILED"


def test_FalhaAoInvalidarATemporariaNaoTrocaASenha(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cenario 1.4: a senha nova nunca vale ao lado da temporaria antiga."""
    reset_token = harness.reset_token()

    def fail(*args, **kwargs):
        raise RuntimeError("banco fora")

    monkeypatch.setattr(harness.temporary, "invalidate_active", fail)

    with pytest.raises(RuntimeError):
        harness.auth.confirm_password_reset(reset_token, NEW_PASSWORD)

    assert harness.credentials.get_by_id(USER_ID).password_hash is None


@pytest.mark.parametrize(
    ("status", "with_password"),
    [("invited", False), ("invitation_expired", False), ("invitation_expired", True)],
    ids=["convidado-sem-definitiva", "expirado-sem-definitiva", "expirado-com-definitiva"],
)
def test_ConvidadoNaoRedefineEARespostaEAMesma(
    harness: Harness, hashes: dict[str, str], status: str, with_password: bool
) -> None:
    """Cenario 1.4: recusado em silencio, sem revelar se a conta existe nem a situacao dela.

    O convite expirado nao inicia sessao (RN-AUTH-01), entao nao redefine nem com senha.
    """
    if with_password:
        harness.credentials.save(UserCredential(USER_ID, hashes[OLD_PASSWORD], ("governanca",)))
    harness.set_status(status)

    forgot = harness.auth.request_password_reset(EMAIL)
    verify = harness.auth.verify_password_code(EMAIL, "123456")

    assert harness.reset_sender.codes == []
    assert forgot == harness.auth.request_password_reset("ninguem@exemplo.com")
    assert verify == harness.auth.verify_password_code("ninguem@exemplo.com", "123456")
    assert verify["error"]["code"] == PASSWORD_CODE_INVALID_CODE
    # O motivo registrado e o mesmo da conta inexistente.
    denied = {
        event.reason
        for event in harness.audit.list_events()
        if event.event_type == AuditEventType.PASSWORD_RESET_REQUEST_DENIED
    }
    assert denied == {"user_not_eligible"}


def test_ConvidadoQueJaTrocouASenhaRedefine(harness: Harness) -> None:
    """Decisao de 2026-12-14 (research D5): quem trocou a temporaria e fechou o aplicativo antes
    da primeira leitura do perfil continua `invited`, e ja tem senha definitiva."""
    harness.set_status("invited")
    login = harness.login(TEMPORARY)
    context = harness.auth.get_authenticated_context(login["data"]["access_token"])
    assert context is not None
    harness.auth.request_password_reset(EMAIL)
    assert harness.reset_sender.codes == []
    changed = harness.change.change(
        context, current_password=TEMPORARY, new_password=OLD_PASSWORD, correlation_id="corr-1"
    )
    assert changed is PasswordChangeResult.CHANGED

    response = harness.auth.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    assert response["success"] is True
    assert harness.login(OLD_PASSWORD)["error"]["code"] == "AUTH_LOGIN_FAILED"
    assert harness.login(NEW_PASSWORD)["data"]["password_change_required"] is False


def test_ResetTokenNaoServeParaConvidado(harness: Harness) -> None:
    """Cenario 1.4: a situacao e conferida tambem na ultima etapa, antes de consumir o token."""
    reset_token = harness.reset_token()
    harness.set_status("invited")

    response = harness.auth.confirm_password_reset(reset_token, NEW_PASSWORD)

    assert response["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE
    assert harness.credentials.get_by_id(USER_ID).password_hash is None
    assert harness.temporary.find_active(USER_ID) is not None
    [event] = [
        e for e in harness.audit.list_events() if e.event_type == AuditEventType.PASSWORD_RESET_DENIED
    ]
    assert event.reason == "user_not_eligible"
