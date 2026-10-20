"""Senha temporaria do convite: emissao, revogacao e login (TASK-AUTH-037, ADR-026).

O Servico de Usuarios fica em memoria, a senha usa bcrypt de verdade e o e-mail vai para um
espiao, que guarda a senha bruta so para o teste conseguir fazer login.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
    get_temporary_password_service,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.temporary_password_generator import SYMBOLS
from auth_api.application.temporary_password_service import TemporaryPasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryCredentialRepository,
    InMemoryRateLimiter,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings

USER_ID = "user-3"
EMAIL = "carla.dias@exemplo.com"
ISSUE_PATH = f"/api/v1/auth/users/{USER_ID}/temporary-password"
REVOKE_PATH = f"/api/v1/auth/users/{USER_ID}/temporary-password/revoke"
START = datetime(2026, 10, 20, 12, 0, tzinfo=UTC)


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


@dataclass
class SpyFirstAccessSender:
    sent: list[tuple[str, str]] = field(default_factory=list)
    failing: bool = False

    def send_first_access_email(self, *, email: str, temporary_password: str) -> None:
        if self.failing:
            raise ConnectionRefusedError("SMTP fora do ar")
        self.sent.append((email, temporary_password))


@dataclass
class Harness:
    client: TestClient
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    repository: InMemoryTemporaryPasswordRepository
    sender: SpyFirstAccessSender
    audit: InMemoryAuditRepository
    clock: Clock

    def issue(self, key: str = "convite-1"):
        return self.client.post(ISSUE_PATH, headers={"Idempotency-Key": key})

    def revoke(self, key: str = "cancelamento-1"):
        return self.client.post(REVOKE_PATH, headers={"Idempotency-Key": key})

    def login(self, password: str):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": password, "deviceIdentifier": "celular-1"},
        )

    def last_password(self) -> str:
        return self.sender.sent[-1][1]

    def events(self, event_type: AuditEventType) -> list:
        return [e for e in self.audit.list_events() if e.event_type == event_type]


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings(sura_env="test")
    clock = Clock()
    password_service = PasswordService()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "invited")])
    credentials = InMemoryCredentialRepository()
    repository = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = SpyFirstAccessSender()
    audit = InMemoryAuditRepository()
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens),
        audit_repository=audit,
        clock=clock,
    )
    service = TemporaryPasswordService(
        directory=directory,
        repository=repository,
        password_service=password_service,
        email_sender=sender,
        auth_service=auth_service,
        audit_repository=audit,
        clock=clock,
    )
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: InMemoryRateLimiter()
    app.dependency_overrides[get_temporary_password_service] = lambda: service

    try:
        yield Harness(TestClient(app), directory, credentials, repository, sender, audit, clock)
    finally:
        app.dependency_overrides.clear()


def _error_code(response) -> str:
    return response.json()["error"]["code"]


# --------------------------------------------------------------------------------------
# Emissao
# --------------------------------------------------------------------------------------


def test_EmissaoGravaSoOHashEnviaOEmailEDevolveAValidade(harness: Harness) -> None:
    response = harness.issue()

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"userId": USER_ID, "expiresAt": "2026-10-21T12:00:00Z"},
    }
    [(email, password)] = harness.sender.sent
    assert email == EMAIL
    stored = harness.repository.find_active(USER_ID)
    assert stored.expires_at == START + timedelta(hours=24)
    assert stored.password_hash != password
    assert PasswordService().verify_password(password, stored.password_hash)
    # A credencial existe, mas sem senha definitiva.
    assert harness.credentials.get_by_id(USER_ID) == UserCredential(USER_ID, None)


def test_SenhaGeradaAtendeAPoliticaDoAdr006(harness: Harness) -> None:
    harness.issue()
    password = harness.last_password()

    assert 8 <= len(password) and len(password.encode()) <= 72
    assert any(c.isupper() for c in password)
    assert any(c.islower() for c in password)
    assert any(c.isdigit() for c in password)
    assert any(c in SYMBOLS for c in password)


def test_MesmaChaveNaoGeraOutraSenhaNemOutroEmail(harness: Harness) -> None:
    first = harness.issue("convite-1")
    harness.clock.now = START + timedelta(minutes=10)

    again = harness.issue("convite-1")

    assert again.status_code == 200
    assert again.json() == first.json()
    assert len(harness.sender.sent) == 1


def test_NovaEmissaoInvalidaAAnteriorEAuditaOReenvio(harness: Harness) -> None:
    harness.issue("convite-1")
    harness.clock.now = START + timedelta(hours=2)

    response = harness.issue("convite-2")

    assert response.json()["data"]["expiresAt"] == "2026-10-21T14:00:00Z"
    assert harness.repository.find_active(USER_ID).idempotency_key == "convite-2"
    assert len(harness.events(AuditEventType.TEMPORARY_PASSWORD_ISSUED)) == 1
    assert len(harness.events(AuditEventType.TEMPORARY_PASSWORD_REISSUED)) == 1


def test_ConviteExpiradoTambemRecebeNovaSenha(harness: Harness) -> None:
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "invitation_expired"))

    assert harness.issue().status_code == 200


@pytest.mark.parametrize(
    "status", ["active", "registration_pending", "invitation_cancelled", "inactive", "blocked"]
)
def test_SituacaoForaDoConviteRetorna409(harness: Harness, status: str) -> None:
    harness.directory.put(UserIdentity(USER_ID, EMAIL, status))

    response = harness.issue()

    assert response.status_code == 409
    assert _error_code(response) == "USER_INVALID_STATE"
    assert harness.sender.sent == []


def test_UsuarioDesconhecidoRetorna404(harness: Harness) -> None:
    response = harness.client.post(
        "/api/v1/auth/users/user-nao-existe/temporary-password",
        headers={"Idempotency-Key": "k"},
    )

    assert response.status_code == 404
    assert _error_code(response) == "USER_NOT_FOUND"


def test_EnvioDeEmailForaRetorna503ENenhumaSenhaNovaVale(harness: Harness) -> None:
    harness.issue("convite-1")
    old_password = harness.last_password()
    harness.sender.failing = True
    harness.clock.now = START + timedelta(hours=1)

    response = harness.issue("convite-2")

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    # A anterior continua sendo a vigente; a nova nao existe.
    assert harness.repository.find_active(USER_ID).idempotency_key == "convite-1"
    assert PasswordService().verify_password(
        old_password, harness.repository.find_active(USER_ID).password_hash
    )


def test_ServicoDeUsuariosForaRetorna503SemSenha(harness: Harness) -> None:
    harness.directory.available = False

    response = harness.issue()

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    assert harness.repository.find_active(USER_ID) is None
    assert harness.credentials.get_by_id(USER_ID) is None


def test_ChaveAusenteRetorna400(harness: Harness) -> None:
    response = harness.client.post(ISSUE_PATH)

    assert response.status_code == 400
    assert _error_code(response) == "VALIDATION_ERROR"


# --------------------------------------------------------------------------------------
# Revogacao
# --------------------------------------------------------------------------------------


def test_RevogacaoInvalidaASenhaEEIdempotente(harness: Harness) -> None:
    harness.issue()

    first = harness.revoke()
    again = harness.revoke()

    assert (first.status_code, again.status_code) == (200, 200)
    assert first.json() == again.json() == {"success": True, "data": {"userId": USER_ID}}
    assert harness.repository.find_active(USER_ID) is None
    events = harness.events(AuditEventType.TEMPORARY_PASSWORD_REVOKED)
    assert [e.metadata["temporaryPasswordsInvalidated"] for e in events] == [1, 0]


def test_RevogacaoSemSenhaTemporariaTambemESucesso(harness: Harness) -> None:
    assert harness.revoke().status_code == 200


def test_FalhaNaRevogacaoRetorna503EEAuditada(harness: Harness, monkeypatch) -> None:
    def falha(*args, **kwargs):
        raise RuntimeError("banco fora")

    monkeypatch.setattr(harness.repository, "invalidate_active", falha)

    response = harness.revoke()

    assert response.status_code == 503
    [event] = harness.events(AuditEventType.TEMPORARY_PASSWORD_REVOKED)
    assert event.success is False


# --------------------------------------------------------------------------------------
# Ambiente e sigilo
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("path", [ISSUE_PATH, REVOKE_PATH])
def test_ForaDeLocalETestAsRotasNaoExistem(harness: Harness, path: str) -> None:
    app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(sura_env="development")

    response = harness.client.post(path, headers={"Idempotency-Key": "k"})

    assert response.status_code == 404
    assert harness.sender.sent == []


def test_NenhumaRespostaOuEventoContemASenha(harness: Harness) -> None:
    responses = [harness.issue("convite-1"), harness.issue("convite-2"), harness.revoke()]
    passwords = [password for _, password in harness.sender.sent]

    for password in passwords:
        assert all(password not in r.text for r in responses)
        assert all(password not in repr(e) for e in harness.audit.list_events())
        assert all(password not in str(e.metadata) for e in harness.audit.list_events())
