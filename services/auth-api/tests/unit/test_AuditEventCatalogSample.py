"""Amostra de todos os tipos de evento de auditoria do auth-api (TASK-AUTH-021, ADR-008).

Criterio 3: todo evento tem usuario, acao, recurso, resultado, data e hora e correlacao.
Criterio 7: nenhum evento tem senha, token bruto, codigo de recuperacao ou `resetToken`,
nem nos metadados.

Os servicos reais rodam com repositorios em memoria e bcrypt de verdade. Cada evento vai
ao mesmo tempo para a memoria, como o servico o montou, e para a saida JSON, como a
infraestrutura o grava.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_change_service import PasswordChangeService
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.service_client_registry import ServiceClientRegistry
from auth_api.application.service_token_service import (
    ServiceTokenFailedError,
    ServiceTokenService,
)
from auth_api.application.signing_keys import SigningKeySet, generate_private_key
from auth_api.application.temporary_password_service import TemporaryPasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import (
    AUDIT_EVENT_RESOURCE_TYPES,
    SENSITIVE_AUDIT_METADATA_KEYS,
    AuditCategory,
    AuditEvent,
    AuditEventType,
)
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryCredentialRepository,
    InMemoryDeviceRepository,
    InMemoryPasswordChangeUnit,
    InMemoryPasswordCodeFailureCounter,
    InMemoryPasswordResetRequestRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryTemporaryPasswordRepository,
    StdoutAuditRepository,
    build_session_refresh_unit,
)
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)
from auth_api.settings import AuthSettings

CORRELATION_ID = "corr-amostra-021"
ACTIVE_ID = "user-ativo"
ACTIVE_EMAIL = "ana.souza@exemplo.com"
INVITED_ID = "user-convidado"
INVITED_EMAIL = "bruno.lima@exemplo.com"
EXPIRING_ID = "user-convite-vencido"
EXPIRING_EMAIL = "carla.dias@exemplo.com"
PASSWORD = "Senha#Atual2026"
WRONG_PASSWORD = "Errada#2026"
RESET_PASSWORD = "Redefinida#2026"
CHANGED_PASSWORD = "Alterada#2026"
FIRST_ACCESS_PASSWORD = "PrimeiroAcesso#2026"
PROTECTED_PATH = "/api/v1/auth/me"
SERVICE_SECRET = "segredo-do-usuarios-com-mais-de-32-caracteres"
WRONG_SERVICE_SECRET = "segredo-errado-do-usuarios-com-mais-de-32-caracteres"


@dataclass
class Clock:
    now: datetime = datetime(2026, 11, 3, 12, 0, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


@dataclass
class SpyResetSender:
    codes: list[str] = field(default_factory=list)

    def send_password_reset_code(self, *, email: str, code: str, expires_at: datetime) -> None:
        del email, expires_at
        self.codes.append(code)


@dataclass
class SpyInvitationSender:
    passwords: list[str] = field(default_factory=list)

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        del email
        self.passwords.append(temporary_password)


class FixedRoles:
    """Perfis do Servico de Usuarios; o convidado ainda nao tem perfil na credencial."""

    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        del correlation_id
        return UserAuthorization(user_id=user_id, roles=("operador",), permissions=())


class TeeAuditRepository:
    """Grava o evento como o servico o montou e como a saida JSON o escreve."""

    def __init__(self) -> None:
        self.memory = InMemoryAuditRepository()
        self.stream = io.StringIO()
        self.stdout = StdoutAuditRepository(env="test", stream=self.stream)

    def record(self, event: AuditEvent) -> None:
        self.memory.record(event)
        self.stdout.record(event)

    def json_lines(self) -> list[str]:
        self.stdout.close()
        return self.stream.getvalue().splitlines()


@dataclass
class Sample:
    events: list[AuditEvent]
    lines: list[str]
    secrets: list[str]
    reset_code: str


@pytest.fixture(scope="module")
def sample() -> Sample:
    """Percorre os fluxos do auth-api ate emitir cada tipo de evento do catalogo."""

    settings = AuthSettings(sura_env="test")
    clock = Clock()
    password_service = PasswordService()
    active_hash = password_service.hash_password(PASSWORD)
    directory = InMemoryUserDirectory(
        [
            UserIdentity(ACTIVE_ID, ACTIVE_EMAIL, "active"),
            UserIdentity(INVITED_ID, INVITED_EMAIL, "invited"),
            UserIdentity(EXPIRING_ID, EXPIRING_EMAIL, "invited"),
        ]
    )
    credentials = InMemoryCredentialRepository(
        [UserCredential(user_id=ACTIVE_ID, password_hash=active_hash, roles=("operador",))]
    )
    temporary_passwords = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository(
        inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
        absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
    )
    refresh_tokens = InMemoryRefreshTokenRepository()
    reset_sender = SpyResetSender()
    invitation_sender = SpyInvitationSender()
    audit = TeeAuditRepository()
    auth = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        device_repository=InMemoryDeviceRepository(),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        password_reset_email_sender=reset_sender,
        audit_repository=audit,
        clock=clock,
        roles_resolver=FixedRoles(),
        temporary_password_repository=temporary_passwords,
        password_code_failure_counter=InMemoryPasswordCodeFailureCounter(clock=clock),
        login_lockout=InMemoryLoginLockout(
            max_failures=settings.login_lockout_max_failures,
            duration_seconds=settings.login_lockout_duration_seconds,
            failure_window_seconds=settings.login_lockout_failure_window_seconds,
            notice_interval_seconds=settings.login_lockout_notice_interval_seconds,
            clock=clock,
        ),
    )
    temporary = TemporaryPasswordService(
        directory=directory,
        repository=temporary_passwords,
        password_service=password_service,
        email_sender=invitation_sender,
        auth_service=auth,
        audit_repository=audit,
        clock=clock,
    )
    change = PasswordChangeService(
        repository=temporary_passwords,
        credentials=credentials,
        unit=InMemoryPasswordChangeUnit(temporary_passwords, sessions, refresh_tokens, clock=clock),
        password_service=password_service,
        audit_repository=audit,
        clock=clock,
    )
    tokens: list[str] = []
    corr = {"correlation_id": CORRELATION_ID}

    def login(email: str, password: str, device: str = "aparelho-1") -> dict[str, Any]:
        response = auth.login(email, password, device_identifier=device, **corr)
        assert response["success"] is True
        tokens.extend([response["data"]["access_token"], response["data"]["refresh_token"]])
        return response["data"]

    def refresh(refresh_token: str) -> dict[str, Any]:
        response = auth.refresh(refresh_token, **corr)
        if response["success"]:
            tokens.extend([response["data"]["access_token"], response["data"]["refresh_token"]])
        return response

    # Login, falha de login, renovacao, reuso do refresh token e refresh invalido.
    first = login(ACTIVE_EMAIL, PASSWORD)
    assert auth.login(ACTIVE_EMAIL, WRONG_PASSWORD, device_identifier="aparelho-1", **corr)["success"] is False
    clock.advance(minutes=10)
    assert refresh(first["refresh_token"])["success"] is True
    clock.advance(minutes=1)
    assert refresh(first["refresh_token"])["success"] is False
    assert refresh("nao-e-um-refresh-token")["success"] is False

    # Sessao expirada por inatividade, observada na renovacao.
    idle = login(ACTIVE_EMAIL, PASSWORD)
    clock.advance(seconds=settings.session_inactivity_timeout_seconds + 1)
    assert refresh(idle["refresh_token"])["success"] is True

    # Logout com sucesso e com falha, revogacao de sessao, de dispositivo e de usuario.
    logged = login(ACTIVE_EMAIL, PASSWORD)
    context = auth.get_authenticated_context(logged["access_token"], **corr)
    assert context is not None
    assert auth.logout(context, **corr)["success"] is True
    assert auth.logout(context, **corr)["success"] is False
    revoked = login(ACTIVE_EMAIL, PASSWORD)
    revoked_context = auth.get_authenticated_context(revoked["access_token"], **corr)
    assert revoked_context is not None
    assert auth.revoke_session(revoked_context.session_id, reason="admin", **corr).found is True
    assert auth.revoke_device(ACTIVE_ID, "aparelho-1", reason="manual", **corr).found is True
    auth.revoke_user_on_inactivation(ACTIVE_ID, idempotency_key="inativacao-1", **corr)
    auth.record_access_token_validation_failure("invalid_access_token", path=PROTECTED_PATH, **corr)

    # Bloqueio do login na quinta falha, encerrado pela redefinicao abaixo (SPEC-003).
    for _ in range(settings.login_lockout_max_failures):
        auth.login(ACTIVE_EMAIL, WRONG_PASSWORD, device_identifier="aparelho-1", **corr)

    # Recuperacao de senha: pedido aceito, pedido negado, codigo errado, codigo certo e troca.
    auth.request_password_reset(ACTIVE_EMAIL, **corr)
    auth.request_password_reset("ninguem@exemplo.com", **corr)
    code = reset_sender.codes[-1]
    wrong_code = f"{(int(code) + 1) % 1_000_000:06d}"
    assert auth.verify_password_code(ACTIVE_EMAIL, wrong_code, **corr)["success"] is False
    verified = auth.verify_password_code(ACTIVE_EMAIL, code, **corr)
    assert verified["success"] is True
    reset_token = verified["data"]["reset_token"]
    assert auth.confirm_password_reset(reset_token, RESET_PASSWORD, **corr)["success"] is True

    # Alteracao de senha na sessao comum.
    common = login(ACTIVE_EMAIL, RESET_PASSWORD, device="aparelho-2")
    common_context = auth.get_authenticated_context(common["access_token"], **corr)
    assert common_context is not None
    change.change(
        common_context,
        current_password=RESET_PASSWORD,
        new_password=CHANGED_PASSWORD,
        correlation_id=CORRELATION_ID,
    )

    # Senha temporaria: emissao, reemissao, troca no primeiro acesso, vencimento e cancelamento.
    temporary.issue(INVITED_ID, idempotency_key="convite-1", **corr)
    temporary.issue(INVITED_ID, idempotency_key="convite-2", **corr)
    restricted = login(INVITED_EMAIL, invitation_sender.passwords[-1], device="celular-1")
    restricted_context = auth.get_authenticated_context(restricted["access_token"], **corr)
    assert restricted_context is not None
    auth.record_access_forbidden(
        "password_change_required",
        path=PROTECTED_PATH,
        user_id=restricted_context.user_id,
        session_id=restricted_context.session_id,
        **corr,
    )
    change.change(
        restricted_context,
        current_password=invitation_sender.passwords[-1],
        new_password=FIRST_ACCESS_PASSWORD,
        correlation_id=CORRELATION_ID,
    )
    temporary.issue(EXPIRING_ID, idempotency_key="convite-3", **corr)
    clock.advance(hours=25)
    expired = auth.login(
        EXPIRING_EMAIL, invitation_sender.passwords[-1], device_identifier="celular-2", **corr
    )
    assert expired["success"] is False
    temporary.revoke(EXPIRING_ID, idempotency_key="cancelamento-1", **corr)

    # Token de servico recusado por segredo errado (SPEC-004, FR-016).
    service_secret_hash = hashlib.sha256(SERVICE_SECRET.encode("utf-8")).hexdigest()
    service_tokens = ServiceTokenService(
        registry=ServiceClientRegistry({"usuarios": [service_secret_hash]}),
        signing_keys=SigningKeySet(generate_private_key()),
        issuer=settings.jwt_issuer,
        audit_repository=audit,
        clock=clock,
    )
    with pytest.raises(ServiceTokenFailedError):
        service_tokens.issue("usuarios", WRONG_SERVICE_SECRET, "arquivos", **corr)

    password_hashes = [
        active_hash,
        *(
            credential.password_hash
            for credential in (credentials.get_by_id(ACTIVE_ID), credentials.get_by_id(INVITED_ID))
            if credential is not None and credential.password_hash is not None
        ),
    ]
    secrets = [
        PASSWORD,
        WRONG_PASSWORD,
        RESET_PASSWORD,
        CHANGED_PASSWORD,
        FIRST_ACCESS_PASSWORD,
        *invitation_sender.passwords,
        reset_token,
        *tokens,
        *password_hashes,
        SERVICE_SECRET,
        WRONG_SERVICE_SECRET,
        service_secret_hash,
        hashlib.sha256(WRONG_SERVICE_SECRET.encode("utf-8")).hexdigest(),
    ]

    return Sample(audit.memory.list_events(), audit.json_lines(), secrets, code)


def test_AmostraCobreTodosOsTiposDeEventoDoCatalogo(sample: Sample) -> None:
    assert {event.event_type for event in sample.events} == set(AuditEventType)
    assert len(sample.lines) == len(sample.events)


def test_TodoEventoTemUsuarioAcaoRecursoResultadoDataECorrelacao(sample: Sample) -> None:
    # Criterio 3. O usuario fica vazio so quando a acao nao identifica ninguem, como no
    # login recusado, que nao revela se a conta existe.
    for event in sample.events:
        assert isinstance(event.event_type, AuditEventType)
        assert event.resource_type == AUDIT_EVENT_RESOURCE_TYPES[event.event_type]
        assert event.success in (True, False)
        assert event.created_at.tzinfo is not None
        assert event.correlation_id == CORRELATION_ID

    for line in sample.lines:
        record = json.loads(line)["audit"]
        assert {"userId", "eventType", "resourceType", "resourceId", "success", "createdAt"} <= set(record)
        assert record["resourceType"] == AUDIT_EVENT_RESOURCE_TYPES[AuditEventType(record["eventType"])].value
        assert record["correlationId"] == CORRELATION_ID


def test_EventoComIdentificadorConhecidoTemOIdentificadorDoRecurso(sample: Sample) -> None:
    by_type: dict[AuditEventType, list[AuditEvent]] = {}
    for event in sample.events:
        by_type.setdefault(event.event_type, []).append(event)

    for event in by_type[AuditEventType.SESSION_CREATED]:
        assert event.resource_id == event.session_id is not None
    for event in by_type[AuditEventType.REFRESH_TOKEN_ROTATED]:
        assert event.resource_id == event.refresh_token_id is not None
    for event in by_type[AuditEventType.DEVICE_REVOKED]:
        assert event.resource_id == event.metadata["deviceId"]
    for event in by_type[AuditEventType.PASSWORD_RESET_SUCCEEDED]:
        assert event.resource_id == event.metadata["resetRequestId"]
    for event in by_type[AuditEventType.PASSWORD_CHANGED]:
        assert event.resource_id == event.user_id == ACTIVE_ID
    for event in by_type[AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED]:
        assert event.resource_id == PROTECTED_PATH
    for event in by_type[AuditEventType.ACCESS_FORBIDDEN]:
        assert event.resource_id == PROTECTED_PATH
        assert event.user_id == INVITED_ID
    for event in by_type[AuditEventType.SERVICE_TOKEN_DENIED]:
        assert event.resource_id == "usuarios"
        assert event.reason == "invalidSecret"
        assert event.success is False
    # O recurso nunca e o e-mail.
    for event in sample.events:
        assert event.resource_id not in {ACTIVE_EMAIL, INVITED_EMAIL, EXPIRING_EMAIL}


def test_NenhumEventoTemSenhaTokenBrutoCodigoNemResetToken(sample: Sample) -> None:
    # Criterio 7, no evento montado pelo servico e na linha JSON gravada.
    built = [repr(asdict(event)) for event in sample.events]
    written = sample.lines
    # O codigo tem seis digitos: so conta como vazamento quando aparece isolado.
    code_pattern = re.compile(rf"(?<![0-9A-Za-z]){re.escape(sample.reset_code)}(?![0-9A-Za-z])")

    for text in (*built, *written):
        for secret in sample.secrets:
            assert secret not in text
        assert not code_pattern.search(text)

    for event in sample.events:
        assert not [key for key in event.metadata if key.lower() in SENSITIVE_AUDIT_METADATA_KEYS]


def test_TodoEventoDoAuthApiEDaCategoriaDeSeguranca(sample: Sample) -> None:
    # Criterio 1 e decisoes do executor de 2026-11-15: troca, redefinicao e senha
    # temporaria tambem sao de seguranca; o auth-api nao altera cadastro (ADR-025).
    for line in sample.lines:
        assert json.loads(line)["audit"]["category"] == AuditCategory.SECURITY.value


def test_LoginComSucessoComFalhaEAcessoNegadoSaoEventosDistintos(sample: Sample) -> None:
    # Criterio 1: os tres sao eventos distintos, na categoria de seguranca.
    types = {event.event_type for event in sample.events}
    assert {
        AuditEventType.LOGIN_SUCCEEDED,
        AuditEventType.LOGIN_FAILED,
        AuditEventType.ACCESS_FORBIDDEN,
    } <= types
