"""Recuperacao de senha em tres etapas no AuthService (TASK-AUTH-027, ADR-014)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.application.auth_service import (
    AUTH_PASSWORD_FORGOT_MESSAGE,
    AUTH_PASSWORD_RESET_MESSAGE,
    PASSWORD_CODE_ALREADY_USED_CODE,
    PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE,
    PASSWORD_CODE_EXPIRED_CODE,
    PASSWORD_CODE_INVALID_CODE,
    PASSWORD_RESET_TOKEN_ALREADY_USED_CODE,
    PASSWORD_RESET_TOKEN_EXPIRED_CODE,
    PASSWORD_RESET_TOKEN_INVALID_CODE,
    AuthService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.user_directory import UserDirectoryUnavailableError
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.password_reset_request import (
    EMAIL_SEND_FAILED_REASON,
    PasswordResetCodeStatus,
    PasswordResetTokenStatus,
)
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryPasswordCodeFailureCounter,
    InMemoryPasswordResetRequestRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryUserRepository,
    build_session_refresh_unit,
)
from auth_api.settings import AuthSettings

PASSWORD = "senha-original"
NEW_PASSWORD = "NovaSenha@123"


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


@dataclass
class CapturedCode:
    Email: str
    Code: str
    ExpiresAt: datetime


@dataclass
class CapturingCodeSender:
    Emails: list[CapturedCode] = field(default_factory=list)
    Fail: bool = False

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        if self.Fail:
            raise RuntimeError("smtp indisponivel")

        self.Emails.append(CapturedCode(Email=email, Code=code, ExpiresAt=expires_at))


class FailingAuditRepository:
    def record(self, event: AuditEvent) -> None:
        del event
        raise RuntimeError("audit unavailable")


@dataclass
class Harness:
    service: AuthService
    users: InMemoryUserRepository
    requests: InMemoryPasswordResetRequestRepository
    sessions: InMemorySessionRepository
    refresh_tokens: InMemoryRefreshTokenRepository
    sender: CapturingCodeSender
    audit: InMemoryAuditRepository
    clock: MutableClock
    user: User

    def request_code(self, email: str | None = None) -> str | None:
        before = len(self.sender.Emails)
        response = self.service.request_password_reset(email or self.user.email)
        assert response == {"success": True, "data": {"message": AUTH_PASSWORD_FORGOT_MESSAGE}}

        return self.sender.Emails[-1].Code if len(self.sender.Emails) > before else None

    def verify(self, code: str, email: str | None = None):
        return self.service.verify_password_code(email or self.user.email, code)

    def reset_token(self) -> str:
        code = self.request_code()
        assert code is not None
        response = self.verify(code)
        assert response["success"] is True

        return response["data"]["reset_token"]

    def advance(self, seconds: int) -> None:
        self.clock.CurrentTime += timedelta(seconds=seconds)

    def stored(self):
        return self.requests.list_by_user(self.user.user_id)

    def events(self, event_type: AuditEventType) -> list[AuditEvent]:
        return [event for event in self.audit.list_events() if event.event_type == event_type]


@pytest.fixture(scope="module")
def password_hash() -> str:
    return PasswordService().hash_password(PASSWORD)


@pytest.fixture
def harness(password_hash: str) -> Harness:
    return _build(password_hash)


def _build(
    password_hash: str,
    *,
    status: UserStatus = UserStatus.ACTIVE,
    stored_password_hash: str | None = "",
    directory_status: str | None = None,
    audit_repository=None,
    settings: AuthSettings | None = None,
) -> Harness:
    settings = settings or AuthSettings()
    user = User(
        user_id="user-001",
        email="alice@example.com",
        password_hash=password_hash if stored_password_hash == "" else stored_password_hash,
        status=status,
        roles=("operador",),
        directory_status=directory_status,
    )
    users = InMemoryUserRepository((user,))
    requests = InMemoryPasswordResetRequestRepository()
    sessions = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = CapturingCodeSender()
    audit = InMemoryAuditRepository()
    clock = MutableClock(datetime(2026, 10, 22, 10, 0, tzinfo=UTC))
    service = AuthService(
        users,
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_request_repository=requests,
        password_reset_email_sender=sender,
        audit_repository=audit_repository or audit,
        clock=clock,
        password_code_failure_counter=InMemoryPasswordCodeFailureCounter(clock=clock),
    )

    return Harness(service, users, requests, sessions, refresh_tokens, sender, audit, clock, user)


def _wrong(code: str) -> str:
    return f"{(int(code) + 1) % 1_000_000:06d}"


# Etapa 1 — forgotPassword -------------------------------------------------------------


def test_SolicitacaoEnviaCodigoDeSeisDigitosComValidadeDeDezMinutos(harness: Harness) -> None:
    code = harness.request_code()

    assert code is not None and len(code) == 6 and code.isdigit()
    assert harness.sender.Emails[-1].Email == harness.user.email
    assert harness.sender.Emails[-1].ExpiresAt == harness.clock.CurrentTime + timedelta(minutes=10)
    (stored,) = harness.stored()
    assert stored.code_status == PasswordResetCodeStatus.ACTIVE
    assert stored.reset_token_hash is None


def test_CodigoEPersistidoSomentePorHmacLigadoAoUsuario(harness: Harness) -> None:
    code = harness.request_code()
    (stored,) = harness.stored()

    assert code is not None
    assert len(stored.code_hash) == 64
    assert stored.code_hash != code
    assert code not in repr(stored)
    assert stored.code_hash not in repr(stored)


def test_HashDoCodigoDependeDaChaveConfigurada(password_hash: str) -> None:
    padrao = _build(password_hash)
    outra = _build(password_hash, settings=AuthSettings(password_reset_pepper="outra-chave"))

    assert padrao.service._hash_password_reset_code("user-001", "123456") != (
        outra.service._hash_password_reset_code("user-001", "123456")
    )


@pytest.mark.parametrize(
    ("status", "directory_status", "stored_password_hash"),
    [
        (UserStatus.INACTIVE, "inactive", ""),
        (UserStatus.BLOCKED, "blocked", ""),
        (UserStatus.ACTIVE, "invited", None),
    ],
    ids=["inativo", "bloqueado", "convidado-so-com-temporaria"],
)
def test_SolicitacaoParaContaInaptaRespondeIgualSemEnviar(
    password_hash: str,
    status: UserStatus,
    directory_status: str,
    stored_password_hash: str | None,
) -> None:
    harness = _build(
        password_hash,
        status=status,
        directory_status=directory_status,
        stored_password_hash=stored_password_hash,
    )

    assert harness.request_code() is None
    assert harness.stored() == []


def test_SolicitacaoParaEmailInexistenteRespondeIgualSemEnviar(harness: Harness) -> None:
    assert harness.request_code("ninguem@example.com") is None
    assert harness.sender.Emails == []


def test_NovoPedidoRevogaCodigoAnterior(harness: Harness) -> None:
    harness.request_code()
    harness.advance(60)
    harness.request_code()

    anterior, atual = sorted(harness.stored(), key=lambda r: r.requested_at)
    assert anterior.code_status == PasswordResetCodeStatus.REVOKED
    assert anterior.revoked_reason == "new_password_reset_requested"
    assert atual.code_status == PasswordResetCodeStatus.ACTIVE
    (evento,) = harness.events(AuditEventType.PASSWORD_RESET_TOKEN_CREATED)[1:]
    assert evento.metadata["revokedPreviousResetRequests"] == 1


def test_FalhaNoEnvioDoNovoCodigoMantemOCodigoAnteriorValido(harness: Harness) -> None:
    # Revisao do SURA-Team/SURA#99: as anteriores so sao revogadas depois do envio.
    anterior = harness.request_code()
    assert anterior is not None
    harness.advance(61)
    harness.sender.Fail = True

    assert harness.request_code() is None

    harness.sender.Fail = False
    assert harness.verify(anterior)["success"] is True


def test_FalhaNoEnvioRevogaCodigoENaoBloqueiaNovoPedido(harness: Harness) -> None:
    harness.sender.Fail = True

    assert harness.request_code() is None

    (stored,) = harness.stored()
    assert stored.code_status == PasswordResetCodeStatus.REVOKED
    assert stored.revoked_reason == EMAIL_SEND_FAILED_REASON
    harness.sender.Fail = False
    assert harness.request_code() is not None


def test_FalhaNaAuditoriaNaoDerrubaOFluxo(password_hash: str) -> None:
    harness = _build(password_hash, audit_repository=FailingAuditRepository())

    response = harness.service.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    assert response["success"] is True


# Etapa 2 — verifyPasswordCode ---------------------------------------------------------


def test_CodigoCorretoEmiteResetTokenDeDezMinutos(harness: Harness) -> None:
    code = harness.request_code()
    assert code is not None

    response = harness.verify(code)

    assert response["success"] is True
    assert response["data"]["expires_in"] == 600
    (stored,) = harness.stored()
    assert stored.code_status == PasswordResetCodeStatus.USED
    assert stored.reset_token_status == PasswordResetTokenStatus.ACTIVE
    assert stored.reset_token_expires_at == harness.clock.CurrentTime + timedelta(minutes=10)
    assert stored.reset_token_hash != response["data"]["reset_token"]
    assert len(harness.events(AuditEventType.PASSWORD_RESET_CODE_VERIFIED)) == 1


def test_CincoErrosEsgotamOCodigoEASextaRecebeAttemptsExceeded(harness: Harness) -> None:
    code = harness.request_code()
    assert code is not None

    erros = [harness.verify(_wrong(code))["error"]["code"] for _ in range(5)]
    sexta = harness.verify(code)

    assert erros == [PASSWORD_CODE_INVALID_CODE] * 5
    assert sexta["error"]["code"] == PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE
    (stored,) = harness.stored()
    assert stored.code_status == PasswordResetCodeStatus.ATTEMPTS_EXCEEDED
    assert stored.code_attempt_count == 5


@pytest.mark.parametrize("email", ["alice@example.com", "ninguem@example.com"])
def test_SextaTentativaRespondeIgualParaContaExistenteOuNao(harness: Harness, email: str) -> None:
    # Revisao do SURA-Team/SURA#99: a sexta tentativa nao revela se a conta existe.
    harness.service.request_password_reset(email)
    if any(enviado.Code == "000000" for enviado in harness.sender.Emails):
        pytest.skip("o codigo aleatorio coincidiu com o errado (1 em 1 milhao)")

    respostas = [harness.verify("000000", email=email)["error"]["code"] for _ in range(6)]

    assert respostas == [PASSWORD_CODE_INVALID_CODE] * 5 + [PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE]


def test_ContadorSemPedidoTambemEsgotaParaContaExistente(harness: Harness) -> None:
    respostas = [harness.verify("000000")["error"]["code"] for _ in range(6)]

    assert respostas == [PASSWORD_CODE_INVALID_CODE] * 5 + [PASSWORD_CODE_ATTEMPTS_EXCEEDED_CODE]


def test_NovoPedidoZeraOContadorDoEmail(harness: Harness) -> None:
    for _ in range(5):
        harness.verify("000000", email="ninguem@example.com")

    harness.service.request_password_reset("ninguem@example.com")

    response = harness.verify("000000", email="ninguem@example.com")
    assert response["error"]["code"] == PASSWORD_CODE_INVALID_CODE


def test_CodigoExpiradoNaoContaTentativa(harness: Harness) -> None:
    code = harness.request_code()
    assert code is not None
    harness.advance(600)

    expirado = harness.verify(code)
    errado = harness.verify(_wrong(code))

    assert expirado["error"]["code"] == PASSWORD_CODE_EXPIRED_CODE
    assert errado["error"]["code"] == PASSWORD_CODE_INVALID_CODE
    assert harness.stored()[0].code_attempt_count == 0


def test_CodigoJaValidadoRespondeAlreadyUsed(harness: Harness) -> None:
    code = harness.request_code()
    assert code is not None
    harness.verify(code)

    assert harness.verify(code)["error"]["code"] == PASSWORD_CODE_ALREADY_USED_CODE


def test_CodigoDePedidoAnteriorRespondeAlreadyUsedSemGastarTentativa(harness: Harness) -> None:
    primeiro = harness.request_code()
    harness.advance(60)
    segundo = harness.request_code()
    assert primeiro is not None and segundo is not None
    if primeiro == segundo:
        pytest.skip("os dois codigos aleatorios coincidiram (1 em 1 milhao)")

    response = harness.verify(primeiro)

    assert response["error"]["code"] == PASSWORD_CODE_ALREADY_USED_CODE
    atual = max(harness.stored(), key=lambda r: r.requested_at)
    assert atual.code_attempt_count == 0
    assert harness.verify(segundo)["success"] is True


@pytest.mark.parametrize(
    ("status", "directory_status", "stored_password_hash"),
    [(UserStatus.INACTIVE, "inactive", ""), (UserStatus.ACTIVE, "invited", None)],
    ids=["inativo", "convidado-so-com-temporaria"],
)
def test_ContaInaptaNaValidacaoRespondeCodigoInvalido(
    password_hash: str,
    status: UserStatus,
    directory_status: str,
    stored_password_hash: str | None,
) -> None:
    harness = _build(
        password_hash,
        status=status,
        directory_status=directory_status,
        stored_password_hash=stored_password_hash,
    )

    response = harness.verify("123456")

    assert response["error"]["code"] == PASSWORD_CODE_INVALID_CODE


def test_EmailInexistenteNaValidacaoRespondeCodigoInvalido(harness: Harness) -> None:
    response = harness.verify("123456", email="ninguem@example.com")

    assert response["error"]["code"] == PASSWORD_CODE_INVALID_CODE


# Etapa 3 — resetPassword --------------------------------------------------------------


def test_ResetTokenTrocaASenhaEMarcaOTokenComoUsado(harness: Harness) -> None:
    response = harness.service.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    assert response == {"success": True, "data": {"message": AUTH_PASSWORD_RESET_MESSAGE}}
    updated = harness.users.get_by_id(harness.user.user_id)
    assert updated is not None
    assert PasswordService().verify_password(NEW_PASSWORD, updated.password_hash)
    (stored,) = harness.stored()
    assert stored.reset_token_status == PasswordResetTokenStatus.USED
    assert stored.reset_token_used_at == harness.clock.CurrentTime


def test_ResetRevogaTodasAsSessoesERefreshTokensDoUsuario(harness: Harness) -> None:
    for session_id in ("sessao-celular", "sessao-tablet"):
        harness.sessions.save(
            Session.create(
                session_id=session_id,
                user_id=harness.user.user_id,
                started_at=harness.clock.CurrentTime - timedelta(seconds=60),
            )
        )
        harness.refresh_tokens.save(
            RefreshToken.create(
                refresh_token_id=f"rt-{session_id}",
                user_id=harness.user.user_id,
                session_id=session_id,
                token_hash=f"hash-{session_id}",
                issued_at=harness.clock.CurrentTime - timedelta(seconds=10),
                refresh_token_ttl_seconds=86400,
            )
        )

    harness.service.confirm_password_reset(harness.reset_token(), NEW_PASSWORD)

    for session_id in ("sessao-celular", "sessao-tablet"):
        session = harness.sessions.get_by_id(session_id)
        refresh = harness.refresh_tokens.find_by_hash(f"hash-{session_id}")
        assert session is not None and session.status == SessionStatus.REVOKED
        assert refresh is not None and refresh.status == RefreshTokenStatus.REVOKED
    (sucesso,) = harness.events(AuditEventType.PASSWORD_RESET_SUCCEEDED)
    assert sucesso.metadata["sessionsRevoked"] == 2
    assert sucesso.metadata["refreshTokensRevoked"] == 2


def test_ResetTokenUsadoDuasVezesRecusaASegunda(harness: Harness) -> None:
    reset_token = harness.reset_token()
    harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)

    response = harness.service.confirm_password_reset(reset_token, "OutraSenha@456")

    assert response["error"]["code"] == PASSWORD_RESET_TOKEN_ALREADY_USED_CODE


def test_ResetTokenExpiradoRespondeCodigoProprio(harness: Harness) -> None:
    reset_token = harness.reset_token()
    harness.advance(600)

    response = harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)

    assert response["error"]["code"] == PASSWORD_RESET_TOKEN_EXPIRED_CODE


def test_ResetTokenDesconhecidoRespondeInvalido(harness: Harness) -> None:
    response = harness.service.confirm_password_reset("token-inexistente", NEW_PASSWORD)

    assert response["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE
    (negado,) = harness.events(AuditEventType.PASSWORD_RESET_DENIED)
    assert negado.reason == "reset_token_invalid"


def test_FalhaDoServicoDeUsuariosNaConclusaoNaoConsomeOResetToken(harness: Harness) -> None:
    # Revisao do SURA-Team/SURA#99: o usuario e consultado antes do consumo do token.
    reset_token = harness.reset_token()
    original_get_by_id = harness.users.get_by_id

    def indisponivel(user_id: str, *, correlation_id: str | None = None):
        raise UserDirectoryUnavailableError("diretorio fora do ar")

    harness.users.get_by_id = indisponivel  # type: ignore[method-assign]
    with pytest.raises(UserDirectoryUnavailableError):
        harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)

    harness.users.get_by_id = original_get_by_id  # type: ignore[method-assign]
    assert harness.stored()[0].reset_token_status == PasswordResetTokenStatus.ACTIVE
    assert harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)["success"] is True


def test_ContaInativadaEntreAsEtapasNaoTrocaASenha(harness: Harness) -> None:
    reset_token = harness.reset_token()
    harness.users.save(
        User(
            user_id=harness.user.user_id,
            email=harness.user.email,
            password_hash=harness.user.password_hash,
            status=UserStatus.INACTIVE,
            roles=harness.user.roles,
        )
    )

    response = harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)

    assert response["error"]["code"] == PASSWORD_RESET_TOKEN_INVALID_CODE
    stored_user = harness.users.get_by_id(harness.user.user_id)
    assert stored_user is not None
    assert stored_user.password_hash == harness.user.password_hash


def test_AuditoriaDoFluxoNaoContemCodigoTokenSenhaNemHashes(harness: Harness) -> None:
    code = harness.request_code()
    assert code is not None
    harness.verify(_wrong(code))
    reset_token = harness.verify(code)["data"]["reset_token"]
    harness.service.confirm_password_reset(reset_token, NEW_PASSWORD)
    (stored,) = harness.stored()

    serialized = repr([(e.reason, e.metadata) for e in harness.audit.list_events()])

    for segredo in (code, reset_token, NEW_PASSWORD, stored.code_hash, stored.reset_token_hash):
        assert segredo not in serialized
