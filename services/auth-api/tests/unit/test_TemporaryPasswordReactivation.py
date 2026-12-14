"""Emissao da senha temporaria na reativacao (SPEC-016, cenario 1.4; ADR-056, item 3)."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.api import dependencies
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import (
    AuthorizationCacheUnavailableError,
    UserAuthorization,
)
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.temporary_password_service import (
    TemporaryPasswordInvalidStateError,
    TemporaryPasswordService,
    TemporaryPasswordUserNotFoundError,
)
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEvent, AuditEventType
from auth_api.domain.temporary_password import TemporaryPasswordPurpose
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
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
REACTIVATION = TemporaryPasswordPurpose.REACTIVATION


@pytest.fixture(scope="module")
def old_hash() -> str:
    return PasswordService().hash_password(OLD_PASSWORD)


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


@dataclass
class SpySender:
    invitations: list[tuple[str, str]] = field(default_factory=list)
    reactivations: list[tuple[str, str]] = field(default_factory=list)
    failing: bool = False

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        self._send(self.invitations, email, temporary_password)

    def send_reactivation_email(self, *, email: str, temporary_password: str) -> None:
        self._send(self.reactivations, email, temporary_password)

    def _send(self, box: list[tuple[str, str]], email: str, password: str) -> None:
        if self.failing:
            raise ConnectionRefusedError("SMTP fora do ar")
        box.append((email, password))


class FixedSource:
    def get_authorization(self, user_id, correlation_id=None, access_token=None) -> UserAuthorization:
        return UserAuthorization(user_id=user_id, roles=("recepcao",), permissions=())


@dataclass
class Harness:
    service: TemporaryPasswordService
    auth: AuthService
    authorization: AuthorizationService
    cache: InMemoryAuthorizationCache
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    repository: InMemoryTemporaryPasswordRepository
    sender: SpySender
    audit: InMemoryAuditRepository
    clock: Clock

    def set_status(self, status: str) -> None:
        self.directory.put(UserIdentity(USER_ID, EMAIL, status))

    def login(self, password: str):
        return self.auth.login(EMAIL, password, device_identifier="celular-1")

    def reactivate(self, key: str = "reativacao-1"):
        return self.service.issue(
            USER_ID, idempotency_key=key, purpose=REACTIVATION, correlation_id="corr-1"
        )

    def events(self, event_type: AuditEventType) -> list[AuditEvent]:
        return [event for event in self.audit.list_events() if event.event_type == event_type]

    def reactivation_revocations(self) -> list[AuditEvent]:
        return [
            event
            for event in self.events(AuditEventType.USER_SESSIONS_REVOKED)
            if event.reason == "user_reactivated"
        ]


@pytest.fixture
def harness(old_hash: str) -> Harness:
    """Fabio inativo, com a senha definitiva de antes da inativacao ainda guardada."""

    settings = AuthSettings(sura_env="test")
    clock = Clock()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "inactive")])
    credentials = InMemoryCredentialRepository([UserCredential(USER_ID, old_hash, ("recepcao",))])
    repository = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    cache = InMemoryAuthorizationCache()
    authorization = AuthorizationService(FixedSource(), cache)
    audit = InMemoryAuditRepository()
    sender = SpySender()
    auth = AuthService(
        DirectoryUserRepository(directory, credentials),
        PasswordService(),
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        audit_repository=audit,
        clock=clock,
        roles_resolver=authorization,
        temporary_password_repository=repository,
    )
    service = TemporaryPasswordService(
        directory=directory,
        repository=repository,
        password_service=PasswordService(),
        email_sender=sender,
        auth_service=auth,
        audit_repository=audit,
        authorization_service=authorization,
        clock=clock,
    )

    return Harness(
        service, auth, authorization, cache, directory, credentials, repository, sender, audit, clock
    )


def test_ReativacaoApagaADefinitivaEEmiteATemporariaDeVinteEQuatroHoras(harness: Harness) -> None:
    """Cenario 1.4: a senha anterior a inativacao nao volta a valer."""
    issued = harness.reactivate()

    [(email, password)] = harness.sender.reactivations
    assert email == EMAIL
    assert issued.expires_at == START + timedelta(hours=24)
    assert harness.repository.find_active(USER_ID) == issued
    assert PasswordService().verify_password(password, issued.password_hash)
    # So a senha sai: os perfis locais da credencial ficam como estavam.
    assert harness.credentials.get_by_id(USER_ID) == UserCredential(USER_ID, None, ("recepcao",))
    # O e-mail e o da reativacao, nunca o do convite.
    assert harness.sender.invitations == []


@pytest.mark.parametrize(
    "status",
    ["active", "registration_pending", "invited", "invitation_expired", "invitation_cancelled"],
)
def test_ReativacaoSoParaUsuarioInativo(harness: Harness, status: str, old_hash: str) -> None:
    """E-mail da reativacao: fora de `inactive`, 409 `USER_INVALID_STATE` sem nenhum efeito."""
    harness.set_status(status)

    with pytest.raises(TemporaryPasswordInvalidStateError):
        harness.reactivate()

    assert harness.credentials.get_by_id(USER_ID).password_hash == old_hash
    assert harness.repository.find_active(USER_ID) is None
    assert harness.sender.reactivations == []
    assert harness.reactivation_revocations() == []


def test_ReativacaoDeUsuarioDesconhecido(harness: Harness) -> None:
    with pytest.raises(TemporaryPasswordUserNotFoundError):
        harness.service.issue("ninguem", idempotency_key="k", purpose=REACTIVATION)


def test_ReativacaoSemCredencialCriaUmaSemSenhaDefinitiva(harness: Harness) -> None:
    """Cenario 1.4: inativado antes de ter credencial, ela nasce sem senha, como no convite."""
    harness.directory.put(UserIdentity("user-gil", "gil@exemplo.com", "inactive"))

    harness.service.issue("user-gil", idempotency_key="k", purpose=REACTIVATION)

    assert harness.credentials.get_by_id("user-gil") == UserCredential("user-gil", None)
    [event] = harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED)
    assert event.metadata["previousPasswordInvalidated"] is False


def test_ReativacaoInvalidaATemporariaVigente(harness: Harness) -> None:
    """Cenario 1.4: nenhuma senha anterior, definitiva ou temporaria, continua valendo."""
    harness.set_status("invited")
    harness.service.issue(USER_ID, idempotency_key="convite-1")
    harness.set_status("inactive")

    harness.reactivate()

    old = harness.repository.find_by_idempotency_key(USER_ID, "convite-1")
    assert old.invalidated_at == START
    assert harness.repository.find_active(USER_ID).idempotency_key == "reativacao-1"


def test_ReativacaoRevogaSessoesEInvalidaOCacheDeAutorizacao(harness: Harness) -> None:
    """Cenario 1.4: sessao que sobrou da inativacao cai, e os perfis antigos saem do cache."""
    harness.set_status("active")
    tokens = harness.login(OLD_PASSWORD)["data"]
    assert harness.cache.read(USER_ID).authorization is not None
    harness.set_status("inactive")

    harness.reactivate()

    assert harness.cache.read(USER_ID).authorization is None
    assert harness.auth.get_authenticated_context(tokens["access_token"]) is None
    harness.set_status("active")
    assert harness.auth.refresh(tokens["refresh_token"])["success"] is False
    [event] = harness.reactivation_revocations()
    assert (event.success, event.metadata["sessionsRevoked"]) == (True, 1)


def test_RepeticaoDevolveAEmissaoOriginalSemOutroEmailERevogaDeNovo(harness: Harness) -> None:
    """Cenarios 1.4 e 2.4: repetir com a mesma chave nao gera outra senha nem outro e-mail."""
    first = harness.reactivate()
    harness.authorization.resolve(USER_ID)
    harness.clock.now = START + timedelta(minutes=5)

    again = harness.reactivate()

    assert again == first
    assert len(harness.sender.reactivations) == 1
    assert len(harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED)) == 1
    assert len(harness.reactivation_revocations()) == 2
    assert harness.cache.read(USER_ID).authorization is None


def test_FalhaNoEnvioNaoMudaACredencial(harness: Harness, old_hash: str) -> None:
    """E-mail da reativacao: falha no envio nao apaga a definitiva nem deixa senha nova valida."""
    harness.sender.failing = True

    with pytest.raises(ConnectionRefusedError):
        harness.reactivate()

    assert harness.credentials.get_by_id(USER_ID).password_hash == old_hash
    assert harness.repository.find_active(USER_ID) is None
    assert harness.repository.find_by_idempotency_key(USER_ID, "reativacao-1") is None
    assert harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED) == []
    assert harness.reactivation_revocations() == []

    # A mesma chave pode ser repetida e conclui a emissao.
    harness.sender.failing = False
    harness.reactivate()
    assert len(harness.sender.reactivations) == 1


def test_FalhaNaRevogacaoSobeEARepeticaoConclui(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Cenario 2.4: a emissao nao e confirmada com as sessoes de pe; a mesma chave conclui."""

    def fail(*args, **kwargs):
        raise RuntimeError("banco fora")

    with monkeypatch.context() as patch:
        patch.setattr(harness.auth, "revoke_user", fail)
        with pytest.raises(RuntimeError):
            harness.reactivate()

    [failure] = harness.reactivation_revocations()
    assert failure.success is False

    harness.reactivate()

    assert len(harness.sender.reactivations) == 1
    assert [event.success for event in harness.reactivation_revocations()] == [False, True]


def test_FalhaNoCacheSobe(harness: Harness, monkeypatch: pytest.MonkeyPatch) -> None:
    """Cenario 2.4: sem invalidar o cache de autorizacao, a emissao nao e confirmada."""

    def fail(*args, **kwargs):
        raise AuthorizationCacheUnavailableError

    monkeypatch.setattr(harness.cache, "invalidate_users", fail)

    with pytest.raises(AuthorizationCacheUnavailableError):
        harness.reactivate()


def test_AuditoriaRegistraAFinalidadeSemASenha(
    harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    """Cenario 1.4 e ADR-056, item 8: finalidade, senha anterior e sessoes, nunca a senha."""
    caplog.set_level(logging.DEBUG)

    harness.reactivate()
    harness.reactivate("reativacao-2")

    [issued] = harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED)
    [reissued] = harness.events(AuditEventType.TEMPORARY_PASSWORD_REISSUED)
    assert issued.metadata == {
        "idempotencyKey": "reativacao-1",
        "requestedBy": "usuarios",
        "purpose": "reactivation",
        "previousPasswordInvalidated": True,
        "expiresAt": "2026-12-15T12:00:00+00:00",
    }
    assert (issued.resource_id, issued.correlation_id) == (USER_ID, "corr-1")
    # Na segunda chave, a definitiva ja nao existia.
    assert reissued.metadata["previousPasswordInvalidated"] is False

    logged = caplog.text + "".join(str(record.__dict__) for record in caplog.records)
    audited = "".join(f"{event!r}{event.metadata}" for event in harness.audit.list_events())
    secrets = [password for _, password in harness.sender.reactivations]
    secrets += [harness.repository.find_active(USER_ID).password_hash, OLD_PASSWORD]
    assert len(secrets) == 4
    for secret in secrets:
        assert secret not in logged
        assert secret not in audited


def test_SemFinalidadeOConviteContinuaComoAntes(harness: Harness, old_hash: str) -> None:
    """E-mail da reativacao: sem finalidade vale o convite, que nao apaga a definitiva nem revoga."""
    harness.set_status("invited")

    harness.service.issue(USER_ID, idempotency_key="convite-1")

    assert len(harness.sender.invitations) == 1
    assert harness.sender.reactivations == []
    assert harness.credentials.get_by_id(USER_ID).password_hash == old_hash
    assert harness.events(AuditEventType.USER_SESSIONS_REVOKED) == []
    [event] = harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED)
    assert event.metadata["purpose"] == "invitation"
    assert "previousPasswordInvalidated" not in event.metadata


def test_ServicoHttpRecebeOCacheDeAutorizacaoDasRotas(monkeypatch: pytest.MonkeyPatch) -> None:
    """Cenario 1.4: o cache invalidado na reativacao e o mesmo que as rotas consultam."""
    settings = AuthSettings(sura_env="test", password_reset_email_sender_backend="noop")
    monkeypatch.setattr(dependencies, "get_auth_settings", lambda: settings)

    service = dependencies.get_temporary_password_service()

    assert service._authorization_service is dependencies.get_authorization_service()
