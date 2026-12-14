"""Senha temporaria do convite: emissao, revogacao e login (TASK-AUTH-037, ADR-026).

O Servico de Usuarios fica em memoria, a senha usa bcrypt de verdade e o e-mail vai para um
espiao, que guarda a senha bruta so para o teste conseguir fazer login.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_rate_limiter,
    get_temporary_password_service,
)
from auth_api.api.schemas import TemporaryPasswordIssueRequest
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import UserAuthorization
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
    InMemoryPasswordResetRequestRepository,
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


class FakeRolesResolver:
    """Perfis vindos do Servico de Usuarios: o convite copia os do cargo (ADR-030), e sem
    perfil nenhum token e emitido (RN-AUTH-12)."""

    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        return UserAuthorization(user_id=user_id, roles=("recepcao",), permissions=())


@dataclass
class SpyInvitationSender:
    sent: list[tuple[str, str]] = field(default_factory=list)
    reactivations: list[tuple[str, str]] = field(default_factory=list)
    failing: bool = False

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        if self.failing:
            raise ConnectionRefusedError("SMTP fora do ar")
        self.sent.append((email, temporary_password))

    def send_reactivation_email(self, *, email: str, temporary_password: str) -> None:
        if self.failing:
            raise ConnectionRefusedError("SMTP fora do ar")
        self.reactivations.append((email, temporary_password))


@dataclass
class SpyPasswordResetSender:
    sent: list[str] = field(default_factory=list)

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        del code, expires_at
        self.sent.append(email)


@dataclass
class Harness:
    client: TestClient
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    repository: InMemoryTemporaryPasswordRepository
    sender: SpyInvitationSender
    audit: InMemoryAuditRepository
    clock: Clock
    reset_sender: SpyPasswordResetSender

    def issue(self, key: str = "convite-1", body: object = None):
        return self.client.post(ISSUE_PATH, headers={"Idempotency-Key": key}, json=body)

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
    sender = SpyInvitationSender()
    reset_sender = SpyPasswordResetSender()
    audit = InMemoryAuditRepository()
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        # O mesmo relógio fixo do AuthService: sem ele, a unidade decide pela data real, e o
        # refresh token emitido em START vence 7 dias depois (TASK-AUTH-016).
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        password_reset_email_sender=reset_sender,
        audit_repository=audit,
        clock=clock,
        roles_resolver=FakeRolesResolver(),
        temporary_password_repository=repository,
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
        yield Harness(
            TestClient(app), directory, credentials, repository, sender, audit, clock, reset_sender
        )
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


def test_ReenvioMandaNovoEmailComNovaSenhaEAAnteriorDeixaDeValer(harness: Harness) -> None:
    # TASK-AUTH-041: cada reenvio gera um novo e-mail unico, com a nova senha.
    harness.issue("convite-1")
    harness.clock.now = START + timedelta(hours=1)
    harness.issue("convite-2")

    [(first_email, old_password), (second_email, new_password)] = harness.sender.sent
    assert first_email == second_email == EMAIL
    assert old_password != new_password
    assert harness.login(old_password).status_code == 401
    assert harness.login(new_password).status_code == 200


def test_SenhaNaoApareceEmLogNemEmAuditoria(
    harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    # TASK-AUTH-041 e ADR-026: a senha so existe no e-mail do convite.
    caplog.set_level(logging.DEBUG)
    harness.issue("convite-1")
    harness.issue("convite-2")
    harness.sender.failing = True
    harness.issue("convite-3")
    passwords = [password for _, password in harness.sender.sent]

    logged = caplog.text + "".join(str(record.__dict__) for record in caplog.records)
    audited = "".join(repr(event) for event in harness.audit.list_events())
    assert len(passwords) == 2
    for password in passwords:
        assert password not in logged
        assert password not in audited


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


def test_RevogacaoDerrubaAsSessoesEASenhaDeixaDeEntrar(harness: Harness) -> None:
    harness.issue()
    password = harness.last_password()
    refresh_token = harness.login(password).json()["data"]["refreshToken"]

    harness.revoke()

    renewal = harness.client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})
    assert renewal.status_code == 401
    login = harness.login(password)
    assert login.status_code == 401
    # Convite cancelado usa a resposta neutra.
    assert _error_code(login) == "AUTH_LOGIN_FAILED"


# --------------------------------------------------------------------------------------
# Login com a senha temporaria
# --------------------------------------------------------------------------------------


def test_LoginComASenhaTemporariaValidaAbreSessaoMaisDeUmaVez(harness: Harness) -> None:
    harness.issue()
    password = harness.last_password()
    harness.clock.now = START + timedelta(hours=23, minutes=59)

    first = harness.login(password)
    second = harness.login(password)

    assert (first.status_code, second.status_code) == (200, 200)
    assert first.json()["data"]["user"]["id"] == USER_ID


def test_LoginComASenhaTemporariaAbreSessaoRestrita(harness: Harness) -> None:
    # Criterio 5: a marcacao da TASK-AUTH-036 e preenchida aqui (alternativa (a)).
    harness.issue()
    login = harness.login(harness.last_password()).json()["data"]

    renewal = harness.client.post("/api/v1/auth/refresh", json={"refreshToken": login["refreshToken"]})

    assert login["passwordChangeRequired"] is True
    assert renewal.status_code == 200
    assert renewal.json()["data"]["passwordChangeRequired"] is True


def test_LoginComASenhaDefinitivaNaoERestrito(harness: Harness) -> None:
    harness.issue()
    harness.credentials.save(
        UserCredential(USER_ID, PasswordService().hash_password("Definitiva#2026"))
    )

    login = harness.login("Definitiva#2026")

    assert login.status_code == 200
    assert login.json()["data"]["passwordChangeRequired"] is False


def test_ReemissaoFazASenhaAnteriorPararDeEntrar(harness: Harness) -> None:
    harness.issue("convite-1")
    old_password = harness.last_password()
    harness.issue("convite-2")
    new_password = harness.last_password()

    old = harness.login(old_password)

    assert old.status_code == 401
    assert _error_code(old) == "AUTH_LOGIN_FAILED"
    assert harness.login(new_password).status_code == 200


def test_SenhaTemporariaVencidaRetorna401Proprio(harness: Harness) -> None:
    harness.issue()
    password = harness.last_password()
    harness.clock.now = START + timedelta(hours=24)

    response = harness.login(password)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_TEMPORARY_PASSWORD_EXPIRED"
    assert "accessToken" not in response.text
    [event] = harness.events(AuditEventType.TEMPORARY_PASSWORD_EXPIRED)
    assert (event.user_id, event.success) == (USER_ID, False)


def test_SenhaIncorretaDepoisDoVencimentoContinuaNeutra(harness: Harness) -> None:
    harness.issue()
    harness.clock.now = START + timedelta(days=2)

    response = harness.login("Outra#Senha99")

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_LOGIN_FAILED"


def test_ConviteJaExpiradoNoServicoDeUsuariosAindaOrientaOReenvio(harness: Harness) -> None:
    # O Servico de Usuarios passa o convite a `invitation_expired` quando o `expiresAt`
    # passa; a resposta propria continua chegando ao convidado (RN-AUTH-39).
    harness.issue()
    password = harness.last_password()
    harness.clock.now = START + timedelta(hours=24)
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "invitation_expired"))

    response = harness.login(password)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_TEMPORARY_PASSWORD_EXPIRED"
    assert len(harness.events(AuditEventType.TEMPORARY_PASSWORD_EXPIRED)) == 1


@pytest.mark.parametrize(
    ("password", "elapsed"),
    [("Outra#Senha99", timedelta(hours=25)), (None, timedelta(hours=1))],
    ids=["senha-incorreta", "senha-ainda-no-prazo"],
)
def test_ConviteExpiradoSemSenhaVencidaContinuaNeutro(
    harness: Harness, password: str | None, elapsed: timedelta
) -> None:
    # Fora da senha correta e vencida, `invitation_expired` nao inicia sessao (RN-AUTH-01).
    harness.issue()
    harness.clock.now = START + elapsed
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "invitation_expired"))

    response = harness.login(password or harness.last_password())

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_LOGIN_FAILED"


def test_ConvidadoSoComSenhaTemporariaNaoRecebeCodigoDeRedefinicao(harness: Harness) -> None:
    # A credencial criada na emissao nao abre a redefinicao de senha: a troca e pela
    # `changePassword` (ADR-026).
    harness.issue()

    response = harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL})

    assert response.status_code == 200
    assert harness.reset_sender.sent == []
    # Quem decide e a situacao, e nao a senha definitiva (ADR-056, item 5): com a senha ja
    # criada, o convidado so redefine depois de sair de `invited`.
    harness.credentials.save(
        UserCredential(USER_ID, PasswordService().hash_password("Definitiva#2026"))
    )
    harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL})
    assert harness.reset_sender.sent == []
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "registration_pending"))
    harness.client.post("/api/v1/auth/password/forgot", json={"email": EMAIL})
    assert harness.reset_sender.sent == [EMAIL]


def test_SemRepositorioDeSessaoASenhaTemporariaNaoEmiteToken(harness: Harness) -> None:
    # Sem sessao nao ha onde marcar a restricao (TASK-AUTH-036): o login e recusado.
    harness.issue()
    settings = AuthSettings(sura_env="test")
    auth_service = AuthService(
        DirectoryUserRepository(harness.directory, harness.credentials),
        PasswordService(),
        JwtTokenService(settings=settings),
        settings=settings,
        clock=harness.clock,
        roles_resolver=FakeRolesResolver(),
        temporary_password_repository=harness.repository,
    )

    response = auth_service.login(EMAIL, harness.last_password(), device_identifier="celular-1")

    assert response["success"] is False
    assert response["error"]["code"] == "AUTH_LOGIN_FAILED"


# --------------------------------------------------------------------------------------
# Formato das respostas, conforme `issueTemporaryPassword` e `revokeTemporaryPassword`
# do contrato de Autenticacao e Acessos (docs-sura)
# --------------------------------------------------------------------------------------


def _keys(value, prefix: str = "") -> set[str]:
    if not isinstance(value, dict):
        return set()

    keys: set[str] = set()
    for key, item in value.items():
        path = f"{prefix}{key}"
        keys.add(path)
        keys |= _keys(item, f"{path}.")

    return keys


def test_RespostasTemSoAsChavesDoContrato(harness: Harness) -> None:
    error = {"success", "error", "error.code", "error.message"}
    harness.directory.put(UserIdentity("user-ativo", "ativo@exemplo.com", "active"))

    bodies = {
        "issue200": harness.issue().json(),
        "revoke200": harness.revoke().json(),
        "issue404": harness.client.post(
            "/api/v1/auth/users/nao-existe/temporary-password", headers={"Idempotency-Key": "k"}
        ).json(),
        "issue409": harness.client.post(
            "/api/v1/auth/users/user-ativo/temporary-password", headers={"Idempotency-Key": "k"}
        ).json(),
    }

    assert _keys(bodies["issue200"]) == {"success", "data", "data.userId", "data.expiresAt"}
    assert _keys(bodies["revoke200"]) == {"success", "data", "data.userId"}
    assert _keys(bodies["issue404"]) <= error | {"error.details"}
    assert _keys(bodies["issue409"]) <= error | {"error.details"}
    # `expiresAt` em date-time (RFC 3339), em UTC.
    assert datetime.fromisoformat(bodies["issue200"]["data"]["expiresAt"]).tzinfo is not None


# --------------------------------------------------------------------------------------
# Ambiente e sigilo
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("ambiente", ["development", "production"])
@pytest.mark.parametrize("path", [ISSUE_PATH, REVOKE_PATH])
def test_ForaDeLocalETestSemTokenDeServicoRetorna401(
    harness: Harness, path: str, ambiente: str
) -> None:
    # SPEC-004 (ADR-031): a rota existe fora de local e test e exige o token de servico.
    app.dependency_overrides[get_auth_settings] = lambda: AuthSettings(sura_env=ambiente)

    response = harness.client.post(path, headers={"Idempotency-Key": "k"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.sender.sent == []
    assert harness.audit.list_events() == []


def test_NenhumaRespostaOuEventoContemASenha(harness: Harness) -> None:
    responses = [harness.issue("convite-1"), harness.issue("convite-2"), harness.revoke()]
    passwords = [password for _, password in harness.sender.sent]

    for password in passwords:
        assert all(password not in r.text for r in responses)
        assert all(password not in repr(e) for e in harness.audit.list_events())
        assert all(password not in str(e.metadata) for e in harness.audit.list_events())


# --------------------------------------------------------------------------------------
# Finalidade da emissao: `TemporaryPasswordIssueInput` (SPEC-016, ADR-056, item 3)
# --------------------------------------------------------------------------------------

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/autenticacao-e-acessos.openapi.yaml"
)
REACTIVATION = {"purpose": "reactivation"}


def test_CorpoSegueOSchemaDoContrato() -> None:
    """E-mail da reativacao: o corpo aceito e o do contrato oficial, opcional."""
    contract = yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))
    operation = contract["paths"]["/auth/users/{userId}/temporary-password"]["post"]
    expected = contract["components"]["schemas"]["TemporaryPasswordIssueInput"]
    schema = TemporaryPasswordIssueRequest.model_json_schema()
    purpose = schema["$defs"]["TemporaryPasswordPurpose"]

    assert operation["requestBody"]["required"] is False
    assert schema["additionalProperties"] is expected["additionalProperties"] is False
    assert set(schema["properties"]) == set(expected["properties"]) == {"purpose"}
    assert purpose["enum"] == expected["properties"]["purpose"]["enum"]
    assert schema["properties"]["purpose"]["default"] == expected["properties"]["purpose"]["default"]
    assert "required" not in schema and "required" not in expected


@pytest.mark.parametrize(
    "body", [None, {}, {"purpose": "invitation"}], ids=["sem-corpo", "vazio", "invitation"]
)
def test_ConviteContinuaComoAntes(harness: Harness, body: object) -> None:
    """E-mail da reativacao: sem corpo ou com `invitation`, o e-mail e o efeito sao os do convite."""
    old = UserCredential(USER_ID, "hash-definitiva")
    harness.credentials.save(old)

    response = harness.issue(body=body)

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {"userId": USER_ID, "expiresAt": "2026-10-21T12:00:00Z"},
    }
    assert len(harness.sender.sent) == 1
    assert harness.sender.reactivations == []
    assert harness.credentials.get_by_id(USER_ID) == old
    assert harness.events(AuditEventType.USER_SESSIONS_REVOKED) == []


def test_ReativacaoDeInativoRespondeOMesmoEnvelopeEEnviaOEmailProprio(harness: Harness) -> None:
    """Cenario 1.4: 200 com `TemporaryPasswordIssued`, sem a senha, e a definitiva apagada."""
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "inactive"))
    harness.credentials.save(UserCredential(USER_ID, "hash-definitiva"))

    response = harness.issue("reativacao-1", REACTIVATION)
    again = harness.issue("reativacao-1", REACTIVATION)

    assert response.status_code == again.status_code == 200
    assert response.json() == again.json() == {
        "success": True,
        "data": {"userId": USER_ID, "expiresAt": "2026-10-21T12:00:00Z"},
    }
    assert harness.sender.sent == []
    [(email, password)] = harness.sender.reactivations
    assert email == EMAIL
    assert password not in response.text
    assert harness.credentials.get_by_id(USER_ID).password_hash is None
    assert len(harness.events(AuditEventType.USER_SESSIONS_REVOKED)) == 2


@pytest.mark.parametrize("status", ["invited", "invitation_expired", "active"])
def test_ReativacaoForaDeInativoRetorna409(harness: Harness, status: str) -> None:
    """Cenario 2.1: so o inativo e reativavel."""
    harness.directory.put(UserIdentity(USER_ID, EMAIL, status))

    response = harness.issue("reativacao-1", REACTIVATION)

    assert response.status_code == 409
    assert _error_code(response) == "USER_INVALID_STATE"
    assert harness.sender.reactivations == []


def test_FalhaNoEnvioDaReativacaoRetorna503SemMudarACredencial(harness: Harness) -> None:
    """E-mail da reativacao: 503, nenhuma senha nova vale e a definitiva nao e apagada."""
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "inactive"))
    harness.credentials.save(UserCredential(USER_ID, "hash-definitiva"))
    harness.sender.failing = True

    response = harness.issue("reativacao-1", REACTIVATION)

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    assert harness.credentials.get_by_id(USER_ID).password_hash == "hash-definitiva"
    assert harness.repository.find_active(USER_ID) is None


@pytest.mark.parametrize(
    ("body", "field_name"),
    [
        ({"purpose": "outra"}, "purpose"),
        ({"purpose": None}, "purpose"),
        ({"purpose": "reactivation", "email": "x@exemplo.com"}, "email"),
    ],
    ids=["finalidade-desconhecida", "finalidade-nula", "campo-a-mais"],
)
def test_CorpoInvalidoRetorna400(harness: Harness, body: object, field_name: str) -> None:
    """Cenario 2.2: validacao estrita do ADR-011, sem emitir nada."""
    harness.directory.put(UserIdentity(USER_ID, EMAIL, "inactive"))

    response = harness.issue("reativacao-1", body)

    assert response.status_code == 400
    assert _error_code(response) == "VALIDATION_ERROR"
    assert response.json()["error"]["details"]["field"] == field_name
    assert harness.repository.find_active(USER_ID) is None
