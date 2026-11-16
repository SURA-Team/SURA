"""Troca de senha no primeiro acesso e sessao restrita (TASK-AUTH-039, ADR-026, RN-AUTH-38).

Mesmo arranjo do teste da TASK-AUTH-037: o Servico de Usuarios fica em memoria, a senha
usa bcrypt de verdade e o e-mail vai para um espiao, que guarda a senha temporaria so para
o teste conseguir entrar com ela.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.api.dependencies import (
    get_auth_context_allowing_restricted_session,
    get_auth_service,
    get_auth_settings,
    get_authorization_service,
    get_password_change_service,
    get_rate_limiter,
    get_temporary_password_service,
)
from auth_api.api.routes import auth_router
from auth_api.application.auth_service import AuthService
from auth_api.application.authorization_service import AuthorizationService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_change_service import (
    PasswordChangeService,
)
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import Permission, UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.temporary_password_service import TemporaryPasswordService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditCategory, AuditEventType, audit_category
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryAuthorizationCache,
    InMemoryCredentialRepository,
    InMemoryPasswordChangeUnit,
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
START = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)
DEFINITIVE = "Definitiva#2026"
NEW_PASSWORD = "NovaSenha#2026"
ME_PATH = "/api/v1/auth/me"
PERMISSIONS_PATH = "/api/v1/auth/me/permissions"
LOGOUT_PATH = "/api/v1/auth/logout"
CHANGE_PATH = "/api/v1/auth/password/change"
REFRESH_PATH = "/api/v1/auth/refresh"


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


class FakeAuthorizationSource:
    """Perfis e permissoes vindos do Servico de Usuarios; o convite copia os do cargo (ADR-030)."""

    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        return self.get_authorization(user_id)

    def get_authorization(
        self,
        user_id: str,
        correlation_id: str | None = None,
        access_token: str | None = None,
    ) -> UserAuthorization:
        del correlation_id, access_token
        return UserAuthorization(
            user_id=user_id,
            roles=("recepcao",),
            permissions=(Permission(code="structures.properties.read"),),
        )


@dataclass
class SpyInvitationSender:
    sent: list[str] = field(default_factory=list)

    def send_invitation_email(self, *, email: str, temporary_password: str) -> None:
        del email
        self.sent.append(temporary_password)


@dataclass
class Harness:
    client: TestClient
    directory: InMemoryUserDirectory
    credentials: InMemoryCredentialRepository
    temporary_passwords: InMemoryTemporaryPasswordRepository
    sessions: InMemorySessionRepository
    refresh_tokens: InMemoryRefreshTokenRepository
    sender: SpyInvitationSender
    audit: InMemoryAuditRepository
    clock: Clock
    service: TemporaryPasswordService
    unit: InMemoryPasswordChangeUnit

    def change(self, access_token: str | None, current: str, new: str = NEW_PASSWORD):
        headers = _bearer(access_token) if access_token else {}
        return self.client.post(
            CHANGE_PATH,
            json={"currentPassword": current, "newPassword": new},
            headers=headers,
        )

    def refresh(self, refresh_token: str):
        return self.client.post(REFRESH_PATH, json={"refreshToken": refresh_token})

    def nothing_changed(self) -> bool:
        """A senha temporaria vale, o convidado nao tem senha definitiva e as sessoes seguem restritas."""

        return (
            self.temporary_passwords.find_active(USER_ID) is not None
            and self.credentials.get_by_id(USER_ID).password_hash is None
            and all(
                session.password_change_required
                for session in self.sessions.find_by_user(USER_ID)
            )
        )

    def temporary_password(self) -> str:
        """Emite a senha temporaria do convite, como o Servico de Usuarios faz."""

        self.service.issue(USER_ID, idempotency_key=f"convite-{len(self.sender.sent) + 1}")
        return self.sender.sent[-1]

    def login(self, password: str, device: str = "celular-1"):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": password, "deviceIdentifier": device},
        )

    def restricted_login(self) -> dict:
        response = self.login(self.temporary_password())
        assert response.status_code == 200
        assert response.json()["data"]["passwordChangeRequired"] is True
        return response.json()["data"]


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings(sura_env="test")
    clock = Clock()
    password_service = PasswordService()
    directory = InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "invited")])
    credentials = InMemoryCredentialRepository()
    temporary_passwords = InMemoryTemporaryPasswordRepository(credentials)
    sessions = InMemorySessionRepository()
    refresh_tokens = InMemoryRefreshTokenRepository()
    sender = SpyInvitationSender()
    audit = InMemoryAuditRepository()
    source = FakeAuthorizationSource()
    auth_service = AuthService(
        DirectoryUserRepository(directory, credentials),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        password_reset_request_repository=InMemoryPasswordResetRequestRepository(),
        audit_repository=audit,
        clock=clock,
        roles_resolver=source,
        temporary_password_repository=temporary_passwords,
    )
    service = TemporaryPasswordService(
        directory=directory,
        repository=temporary_passwords,
        password_service=password_service,
        email_sender=sender,
        auth_service=auth_service,
        audit_repository=audit,
        clock=clock,
    )
    authorization_service = AuthorizationService(source, InMemoryAuthorizationCache())
    unit = InMemoryPasswordChangeUnit(
        temporary_passwords, sessions, refresh_tokens, clock=clock
    )
    change_service = PasswordChangeService(
        repository=temporary_passwords,
        credentials=credentials,
        unit=unit,
        password_service=password_service,
        audit_repository=audit,
        clock=clock,
    )
    rate_limiter = InMemoryRateLimiter()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter
    app.dependency_overrides[get_temporary_password_service] = lambda: service
    app.dependency_overrides[get_authorization_service] = lambda: authorization_service
    app.dependency_overrides[get_password_change_service] = lambda: change_service

    try:
        yield Harness(
            TestClient(app),
            directory,
            credentials,
            temporary_passwords,
            sessions,
            refresh_tokens,
            sender,
            audit,
            clock,
            service,
            unit,
        )
    finally:
        app.dependency_overrides.clear()


def _bearer(access_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _error_code(response) -> str:
    return response.json()["error"]["code"]


# --------------------------------------------------------------------------------------
# Sessao restrita (RN-AUTH-38)
# --------------------------------------------------------------------------------------


def test_SessaoRestritaNegaPermissoesMasAceitaMeELogout(harness: Harness) -> None:
    # Criterio 10.
    headers = _bearer(harness.restricted_login()["accessToken"])

    permissions = harness.client.get(PERMISSIONS_PATH, headers=headers)
    me = harness.client.get(ME_PATH, headers=headers)
    logout = harness.client.post(LOGOUT_PATH, headers=headers)

    assert permissions.status_code == 403
    assert permissions.json() == {
        "success": False,
        "error": {
            "code": "AUTH_PASSWORD_CHANGE_REQUIRED",
            "message": "Troque sua senha para continuar.",
            # Sem `requiredPermission`: excecao do ADR-026 ao ADR-019.
            "details": {},
        },
    }
    assert me.status_code == 200
    assert me.json()["data"]["user"]["id"] == USER_ID
    assert logout.status_code == 200


def test_403DaSessaoRestritaGeraEventoDeSegurancaDistintoDo401(harness: Harness) -> None:
    # TASK-AUTH-021, criterio 8 (`RN-AUTH-29`): o 403 gera `accessForbidden`, e o 401
    # continua gerando `accessTokenValidationFailed`, os dois na categoria de seguranca.
    headers = _bearer(harness.restricted_login()["accessToken"])

    assert harness.client.get(PERMISSIONS_PATH, headers=headers).status_code == 403
    assert harness.client.get(PERMISSIONS_PATH).status_code == 401

    events = harness.audit.list_events()
    forbidden = [e for e in events if e.event_type == AuditEventType.ACCESS_FORBIDDEN]
    unauthenticated = [
        e for e in events if e.event_type == AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED
    ]
    assert len(forbidden) == 1
    assert len(unauthenticated) == 1
    assert forbidden[0].user_id == USER_ID
    assert forbidden[0].session_id is not None
    assert forbidden[0].reason == "password_change_required"
    assert forbidden[0].resource_id == forbidden[0].metadata["path"]
    assert forbidden[0].resource_id.endswith(PERMISSIONS_PATH)
    assert forbidden[0].success is False
    assert forbidden[0].correlation_id
    # O IP de origem vai nos eventos de seguranca, inclusive no anonimo (ADR-008).
    assert forbidden[0].ip_address == "testclient"
    assert unauthenticated[0].ip_address == "testclient"
    assert audit_category(AuditEventType.ACCESS_FORBIDDEN) == AuditCategory.SECURITY
    assert audit_category(AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED) == AuditCategory.SECURITY


def test_RotasLiberadasDaSessaoRestritaNaoGeramAccessForbidden(harness: Harness) -> None:
    headers = _bearer(harness.restricted_login()["accessToken"])

    assert harness.client.get(ME_PATH, headers=headers).status_code == 200

    assert not [
        e for e in harness.audit.list_events() if e.event_type == AuditEventType.ACCESS_FORBIDDEN
    ]


def test_SessaoComumContinuaComPermissoes(harness: Harness) -> None:
    harness.credentials.save(UserCredential(USER_ID, PasswordService().hash_password(DEFINITIVE)))

    login = harness.login(DEFINITIVE).json()["data"]
    response = harness.client.get(PERMISSIONS_PATH, headers=_bearer(login["accessToken"]))

    assert login["passwordChangeRequired"] is False
    assert response.status_code == 200


def test_SemTokenAsRotasLiberadasContinuamCom401(harness: Harness) -> None:
    for method, path in (("GET", ME_PATH), ("POST", LOGOUT_PATH), ("GET", PERMISSIONS_PATH)):
        response = harness.client.request(method, path)

        assert response.status_code == 401
        assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"


# Rotas que aceitam a sessao restrita; toda outra rota protegida a nega por padrao.
ROTAS_LIBERADAS_A_SESSAO_RESTRITA = {"/auth/me", "/auth/logout", "/auth/password/change"}


def test_SoAsRotasLiberadasAceitamASessaoRestrita() -> None:
    liberadas = {
        route.path
        for route in auth_router.routes
        if isinstance(route, APIRoute)
        and any(
            dependency.call is get_auth_context_allowing_restricted_session
            for dependency in route.dependant.dependencies
        )
    }

    assert liberadas == ROTAS_LIBERADAS_A_SESSAO_RESTRITA


# --------------------------------------------------------------------------------------
# Troca concluida
# --------------------------------------------------------------------------------------


def test_TrocaNaSessaoRestritaRetorna200ComMessageEnvelope(harness: Harness) -> None:
    # Criterio 1.
    harness.temporary_password()
    login = harness.login(harness.sender.sent[-1]).json()["data"]

    response = harness.change(login["accessToken"], harness.sender.sent[-1])

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"message": "Senha alterada com sucesso."}}


def test_DepoisDaTrocaASenhaTemporariaDa401EANovaEntraSemRestricao(harness: Harness) -> None:
    # Criterio 2.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]
    harness.change(login["accessToken"], temporary)

    old = harness.login(temporary)
    new = harness.login(NEW_PASSWORD)

    assert old.status_code == 401
    assert _error_code(old) == "AUTH_LOGIN_FAILED"
    assert new.status_code == 200
    assert new.json()["data"]["passwordChangeRequired"] is False


def test_ConvidadoSemSenhaDefinitivaPassaATerASenhaNova(harness: Harness) -> None:
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]
    assert harness.credentials.get_by_id(USER_ID).password_hash is None

    harness.change(login["accessToken"], temporary)

    stored = harness.credentials.get_by_id(USER_ID).password_hash
    assert stored is not None
    assert PasswordService().verify_password(NEW_PASSWORD, stored)


def test_UsuarioAindaInvitedEntraComASenhaNovaNumaSessaoComum(harness: Harness) -> None:
    # A troca nao muda a situacao no Servico de Usuarios, que continua `invited`.
    temporary = harness.temporary_password()
    harness.change(harness.login(temporary).json()["data"]["accessToken"], temporary)

    login = harness.login(NEW_PASSWORD, device="notebook-1").json()["data"]
    permissions = harness.client.get(PERMISSIONS_PATH, headers=_bearer(login["accessToken"]))

    assert harness.directory.get_by_id(USER_ID).status == "invited"
    assert login["passwordChangeRequired"] is False
    assert permissions.status_code == 200


def test_DepoisDaTrocaARenovacaoDaSessaoAtualDevolveFalse(harness: Harness) -> None:
    # Criterio 3.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]
    harness.change(login["accessToken"], temporary)

    renewal = harness.refresh(login["refreshToken"])

    assert renewal.status_code == 200
    assert renewal.json()["data"]["passwordChangeRequired"] is False


def test_DepoisDaTrocaARenovacaoDeOutraSessaoComASenhaTemporariaDa401(harness: Harness) -> None:
    # Criterio 4.
    temporary = harness.temporary_password()
    current = harness.login(temporary, device="celular-1").json()["data"]
    other = harness.login(temporary, device="notebook-1").json()["data"]

    harness.change(current["accessToken"], temporary)

    assert harness.refresh(other["refreshToken"]).status_code == 401
    assert harness.client.get(ME_PATH, headers=_bearer(other["accessToken"])).status_code == 401


def test_DepoisDaTrocaPermissoesNaSessaoAtualRetorna200(harness: Harness) -> None:
    # Criterio 11: o mesmo access token, sem novo login.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]
    headers = _bearer(login["accessToken"])
    assert harness.client.get(PERMISSIONS_PATH, headers=headers).status_code == 403

    harness.change(login["accessToken"], temporary)

    assert harness.client.get(PERMISSIONS_PATH, headers=headers).status_code == 200


# --------------------------------------------------------------------------------------
# Recusas
# --------------------------------------------------------------------------------------


def test_SenhaAtualIncorretaRetorna401ESenhaTemporariaContinuaEntrando(harness: Harness) -> None:
    # Criterio 5.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]

    response = harness.change(login["accessToken"], "Errada#2026")

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.nothing_changed()
    assert harness.login(temporary).status_code == 200


def test_SenhaTemporariaVencidaRetorna401(harness: Harness) -> None:
    temporary = harness.temporary_password()
    harness.clock.now = START + timedelta(hours=23, minutes=59)
    login = harness.login(temporary).json()["data"]
    harness.clock.now = START + timedelta(hours=24, minutes=1)

    response = harness.change(login["accessToken"], temporary)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.credentials.get_by_id(USER_ID).password_hash is None


def test_NovaSenhaIgualATemporariaRetorna400NoCampoNewPassword(harness: Harness) -> None:
    # Criterio 6 (RN-AUTH-40): a senha gerada atende a politica, entao chega a regra.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]

    response = harness.change(login["accessToken"], temporary, new=temporary)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "newPassword"}
    assert harness.nothing_changed()


@pytest.mark.parametrize(
    "new_password",
    [
        "semmaiuscula#2026",
        "SEMMINUSCULA#2026",
        "SemNumero#Aqui",
        "SemSimbolo2026",
        # 39 caracteres, mas 74 bytes em UTF-8: recusada, sem truncagem.
        "Ab1#" + "ç" * 35,
    ],
    ids=["sem-maiuscula", "sem-minuscula", "sem-numero", "sem-simbolo", "acima-de-72-bytes"],
)
def test_NovaSenhaForaDaPoliticaRetorna400(harness: Harness, new_password: str) -> None:
    # Criterio 7.
    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]

    response = harness.change(login["accessToken"], temporary, new=new_password)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "newPassword"}
    assert new_password not in response.text
    assert harness.nothing_changed()


def test_SenhaAtualAcimaDe72BytesRetorna400(harness: Harness) -> None:
    # 37 caracteres, 74 bytes: a senha atual tambem tem o limite real de 72 bytes.
    harness.temporary_password()
    login = harness.login(harness.sender.sent[-1]).json()["data"]

    response = harness.change(login["accessToken"], "ç" * 37)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "currentPassword"}
    assert harness.nothing_changed()


def test_TrocaSemAccessTokenRetorna401(harness: Harness) -> None:
    # Criterio 8.
    response = harness.change(None, "Qualquer#2026")

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"


def test_SextaTrocaEm300SegundosRetorna429(harness: Harness) -> None:
    # Criterio 12: 5 a cada 300 segundos, como forgot e reset.
    harness.temporary_password()
    login = harness.login(harness.sender.sent[-1]).json()["data"]

    responses = [harness.change(login["accessToken"], "Errada#2026") for _ in range(6)]

    assert [r.status_code for r in responses] == [401] * 5 + [429]
    assert _error_code(responses[-1]) == "AUTH_RATE_LIMIT_EXCEEDED"
    assert int(responses[-1].headers["Retry-After"]) > 0


def test_SemLimitadorATrocaRetorna503(harness: Harness) -> None:
    class Unavailable:
        def hit(self, *args, **kwargs):
            raise ConnectionError("Redis fora")

    temporary = harness.temporary_password()
    login = harness.login(temporary).json()["data"]
    app.dependency_overrides[get_rate_limiter] = lambda: Unavailable()

    response = harness.change(login["accessToken"], temporary)

    assert response.status_code == 503
    assert _error_code(response) == "AUTH_RATE_LIMIT_UNAVAILABLE"
    assert harness.nothing_changed()


def test_FalhaNaConfirmacaoRetorna503EAuditaSemMudarNada(harness: Harness, monkeypatch) -> None:
    # Criterio 13 na rota; a transacao desfeita no meio fica no teste da unidade.
    temporary = harness.temporary_password()
    current = harness.login(temporary, device="celular-1").json()["data"]
    other = harness.login(temporary, device="notebook-1").json()["data"]

    def falha(change):
        raise RuntimeError("banco fora")

    monkeypatch.setattr(harness.unit, "complete", falha)

    response = harness.change(current["accessToken"], temporary)

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    assert harness.nothing_changed()
    assert harness.refresh(other["refreshToken"]).status_code == 200
    [event] = _change_events(harness)
    assert (event.success, event.reason) == (False, "confirmation_failed")


# --------------------------------------------------------------------------------------
# Auditoria e sigilo
# --------------------------------------------------------------------------------------


def test_TrocaGeraEventoDeAuditoriaSemSenhasNemHashes(harness: Harness, caplog) -> None:
    # Criterio 14.
    caplog.set_level(logging.DEBUG)
    temporary = harness.temporary_password()
    login = harness.login(temporary, device="celular-1").json()["data"]
    harness.login(temporary, device="notebook-1")
    temporary_hash = harness.temporary_passwords.find_active(USER_ID).password_hash
    responses = [
        harness.change(login["accessToken"], "Errada#2026"),
        harness.client.post(
            CHANGE_PATH,
            json={"currentPassword": temporary, "newPassword": NEW_PASSWORD},
            headers={**_bearer(login["accessToken"]), CORRELATION_ID_HEADER: "corr-039"},
        ),
    ]
    new_hash = harness.credentials.get_by_id(USER_ID).password_hash

    denied, changed = _change_events(harness)
    assert (denied.success, denied.reason) == (False, "invalid_current_password")
    [current] = [s for s in harness.sessions.find_by_user(USER_ID) if s.status == SessionStatus.ACTIVE]
    assert (changed.success, changed.user_id, changed.session_id) == (
        True,
        USER_ID,
        current.session_id,
    )
    # Correlacao e recurso em campos proprios do evento (TASK-AUTH-021).
    assert changed.correlation_id == "corr-039"
    assert (changed.resource_type, changed.resource_id) == ("user", USER_ID)
    assert (changed.metadata["sessionsRevoked"], changed.metadata["refreshTokensRevoked"]) == (1, 1)
    secrets = (temporary, NEW_PASSWORD, "Errada#2026", temporary_hash, new_hash)
    for secret in secrets:
        assert all(secret not in response.text for response in responses)
        assert all(secret not in repr(event) for event in harness.audit.list_events())
        assert all(secret not in str(event.metadata) for event in harness.audit.list_events())
        assert secret not in caplog.text


# --------------------------------------------------------------------------------------
# Contrato: `changePassword`, `ChangePasswordRequest` e `PasswordChangeRequired`
# (contrato de Autenticacao e Acessos do docs-sura)
# --------------------------------------------------------------------------------------

_MESSAGE_ENVELOPE = {"success", "data", "data.message"}
_ERROR = {"success", "error", "error.code", "error.message", "error.details"}


def _keys(value, prefix: str = "") -> set[str]:
    if not isinstance(value, dict):
        return set()

    keys: set[str] = set()
    for key, item in value.items():
        path = f"{prefix}{key}"
        keys.add(path)
        keys |= _keys(item, f"{path}.")

    return keys


def test_RespostasDaTrocaTemSoAsChavesDoContrato(harness: Harness) -> None:
    # Criterio 15.
    temporary = harness.temporary_password()
    restricted = harness.login(temporary).json()["data"]["accessToken"]
    bodies = {
        "401": harness.change(restricted, "Errada#2026"),
        "400": harness.change(restricted, temporary, new=temporary),
        "403PasswordChangeRequired": harness.client.get(
            PERMISSIONS_PATH, headers=_bearer(restricted)
        ),
        "200": harness.change(restricted, temporary),
    }
    # Na sessao comum, a mesma rota altera a senha (TASK-AUTH-032).
    common = harness.login(NEW_PASSWORD).json()["data"]["accessToken"]
    bodies["200Common"] = harness.change(common, NEW_PASSWORD, new="OutraSenha#2027")

    assert {name: response.status_code for name, response in bodies.items()} == {
        "401": 401,
        "400": 400,
        "403PasswordChangeRequired": 403,
        "200": 200,
        "200Common": 200,
    }
    assert _keys(bodies["200"].json()) == _MESSAGE_ENVELOPE
    assert _keys(bodies["200Common"].json()) == _MESSAGE_ENVELOPE
    for name in ("401", "400", "403PasswordChangeRequired"):
        assert _keys(bodies[name].json()) <= _ERROR | {"error.details.field"}, name
    # Sem `requiredPermission` (excecao do ADR-026 ao ADR-019).
    assert bodies["403PasswordChangeRequired"].json()["error"]["details"] == {}


def test_CorpoDaTrocaPublicadoComoNoContrato() -> None:
    operation = app.openapi()["paths"]["/api/v1/auth/password/change"]["post"]
    reference = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"]
    schema = app.openapi()["components"]["schemas"][reference.rsplit("/", 1)[-1]]

    assert reference.endswith("/ChangePasswordRequest")
    assert sorted(schema["required"]) == ["currentPassword", "newPassword"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["currentPassword"]["maxLength"] == 72
    assert schema["properties"]["newPassword"]["minLength"] == 8
    assert schema["properties"]["newPassword"]["maxLength"] == 72


def _change_events(harness: Harness) -> list:
    return [
        event
        for event in harness.audit.list_events()
        if event.event_type == AuditEventType.FIRST_ACCESS_PASSWORD_CHANGED
    ]


def test_CorrelationIdForaDoFormatoNaoVaiParaAAuditoria(harness: Harness) -> None:
    forged = "x" * 500

    assert harness.client.get(PERMISSIONS_PATH, headers={"X-Correlation-ID": forged}).status_code == 401
    assert harness.client.get(PERMISSIONS_PATH, headers={"X-Correlation-ID": "req-001"}).status_code == 401

    first, second = [
        e
        for e in harness.audit.list_events()
        if e.event_type == AuditEventType.ACCESS_TOKEN_VALIDATION_FAILED
    ]
    assert first.correlation_id != forged
    assert len(first.correlation_id) == 36
    assert second.correlation_id == "req-001"
