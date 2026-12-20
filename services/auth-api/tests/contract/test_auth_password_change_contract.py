"""Alteracao de senha na sessao comum (TASK-AUTH-032, RF-AUTH-24, RN-AUTH-22).

A rota e a mesma `changePassword` da TASK-AUTH-039. Aqui as sessoes, os refresh tokens e
a credencial ficam nos repositorios PostgreSQL sobre SQLite, para a falha no meio da
confirmacao desfazer a transacao de verdade. O Servico de Usuarios fica em memoria, e a
senha usa bcrypt de verdade.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sura_common.tracing import CORRELATION_ID_HEADER

from auth_api.api.dependencies import (
    get_auth_service,
    get_auth_settings,
    get_password_change_service,
    get_rate_limiter,
)
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.password_change_service import PasswordChangeService
from auth_api.application.password_service import PasswordService
from auth_api.application.ports.authorization import UserAuthorization
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.user import UserCredential
from auth_api.infrastructure.clients import InMemoryUserDirectory
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryRateLimiter,
    PostgresCredentialRepository,
    PostgresPasswordChangeUnit,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresTemporaryPasswordRepository,
    build_session_refresh_unit,
)
from auth_api.main import app
from auth_api.settings import AuthSettings

USER_ID = "user-7"
EMAIL = "bruno.lima@exemplo.com"
START = datetime(2026, 10, 21, 12, 0, tzinfo=UTC)
CURRENT = "Atual#2026"
NEW_PASSWORD = "NovaSenha#2026"
CHANGE_PATH = "/api/v1/auth/password/change"


@dataclass
class Clock:
    now: datetime = START

    def __call__(self) -> datetime:
        return self.now


class FakeRolesResolver:
    def resolve(self, user_id: str, *, correlation_id: str | None = None) -> UserAuthorization:
        return UserAuthorization(user_id=user_id, roles=("recepcao",), permissions=())


@dataclass
class Harness:
    client: TestClient
    credentials: PostgresCredentialRepository
    audit: InMemoryAuditRepository

    def login(self, password: str, device: str = "celular-1"):
        return self.client.post(
            "/api/v1/auth/login",
            json={"email": EMAIL, "password": password, "deviceIdentifier": device},
        )

    def session(self, device: str = "celular-1") -> dict:
        response = self.login(CURRENT, device)
        assert response.status_code == 200
        assert response.json()["data"]["passwordChangeRequired"] is False
        return response.json()["data"]

    def change(self, access_token: str | None, current: str, new: str = NEW_PASSWORD, **headers):
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        return self.client.post(
            CHANGE_PATH,
            json={"currentPassword": current, "newPassword": new},
            headers=headers,
        )

    def refresh(self, refresh_token: str):
        return self.client.post("/api/v1/auth/refresh", json={"refreshToken": refresh_token})

    def password_is(self, password: str) -> bool:
        return PasswordService().verify_password(
            password, self.credentials.get_by_id(USER_ID).password_hash
        )

    def events(self) -> list:
        return [
            event
            for event in self.audit.list_events()
            if event.event_type == AuditEventType.PASSWORD_CHANGED
        ]


@pytest.fixture
def harness() -> Iterator[Harness]:
    settings = AuthSettings(sura_env="test")
    clock = Clock()
    password_service = PasswordService()
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    credentials = PostgresCredentialRepository(factory)
    credentials.save(UserCredential(USER_ID, password_service.hash_password(CURRENT)))
    temporary_passwords = PostgresTemporaryPasswordRepository(factory)
    sessions = PostgresSessionRepository(factory)
    refresh_tokens = PostgresRefreshTokenRepository(factory)
    audit = InMemoryAuditRepository()
    auth_service = AuthService(
        DirectoryUserRepository(
            InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")]), credentials
        ),
        password_service,
        JwtTokenService(settings=settings, refresh_token_repository=refresh_tokens),
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh_tokens,
        session_refresh_unit=build_session_refresh_unit(sessions, refresh_tokens, clock=clock),
        audit_repository=audit,
        clock=clock,
        roles_resolver=FakeRolesResolver(),
        temporary_password_repository=temporary_passwords,
    )
    change_service = PasswordChangeService(
        repository=temporary_passwords,
        credentials=credentials,
        unit=PostgresPasswordChangeUnit(factory, clock=clock),
        password_service=password_service,
        audit_repository=audit,
        clock=clock,
    )
    rate_limiter = InMemoryRateLimiter()
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    app.dependency_overrides[get_auth_settings] = lambda: settings
    app.dependency_overrides[get_rate_limiter] = lambda: rate_limiter
    app.dependency_overrides[get_password_change_service] = lambda: change_service

    try:
        yield Harness(TestClient(app), credentials, audit)
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def _error_code(response) -> str:
    return response.json()["error"]["code"]


def test_AlteracaoComSenhaAtualCorretaRetorna200EOLoginSoAceitaANova(harness: Harness) -> None:
    # Criterio 1.
    response = harness.change(harness.session()["accessToken"], CURRENT)

    assert response.status_code == 200
    assert response.json() == {"success": True, "data": {"message": "Senha alterada com sucesso."}}
    old = harness.login(CURRENT)
    assert old.status_code == 401
    assert _error_code(old) == "AUTH_LOGIN_FAILED"
    assert harness.login(NEW_PASSWORD).status_code == 200


def test_AlteracaoSemAccessTokenRetorna401(harness: Harness) -> None:
    # Criterio 2.
    response = harness.change(None, CURRENT)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.password_is(CURRENT)


def test_SenhaAtualIncorretaRetorna401EMantemASenhaAnterior(harness: Harness) -> None:
    # Criterio 3.
    response = harness.change(harness.session()["accessToken"], "Errada#2026")

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.password_is(CURRENT)


def test_SemSenhaDefinitivaNaSessaoComumRetorna401(harness: Harness) -> None:
    access_token = harness.session()["accessToken"]
    harness.credentials.save(UserCredential(USER_ID, None))

    response = harness.change(access_token, CURRENT)

    assert response.status_code == 401
    assert _error_code(response) == "AUTH_ACCESS_TOKEN_FAILED"
    assert harness.credentials.get_by_id(USER_ID).password_hash is None


@pytest.mark.parametrize(
    "new_password",
    ["semmaiuscula#2026", "SEMMINUSCULA#2026", "SemNumero#Aqui", "SemSimbolo2026"],
    ids=["sem-maiuscula", "sem-minuscula", "sem-numero", "sem-simbolo"],
)
def test_NovaSenhaSemUmaDasQuatroClassesRetorna400EMantemASenhaAnterior(
    harness: Harness, new_password: str
) -> None:
    # Criterio 4.
    response = harness.change(harness.session()["accessToken"], CURRENT, new=new_password)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": "newPassword"}
    assert harness.password_is(CURRENT)


@pytest.mark.parametrize(
    ("new_password", "regra"),
    [
        ("Aa1!aaa", "8 caracteres"),
        ("NovaSenha1", "simbolo"),
        ("novasenha@1", "maiuscula"),
        ("NOVASENHA@1", "minuscula"),
        ("NovaSenha@", "numero"),
    ],
    ids=["sete-caracteres", "sem-simbolo", "sem-maiuscula", "sem-minuscula", "sem-numero"],
)
def test_NovaSenhaForaDaPoliticaIndicaARegraNaoAtendida(
    harness: Harness, caplog, new_password: str, regra: str
) -> None:
    # TASK-AUTH-017: como na redefinicao, a resposta indica a regra sem devolver a senha
    # (ADR-006, ADR-011).
    response = harness.change(harness.session()["accessToken"], CURRENT, new=new_password)

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": "newPassword"}
    assert regra in response.json()["error"]["message"]
    assert new_password not in response.text
    assert new_password not in caplog.text
    assert harness.password_is(CURRENT)


@pytest.mark.parametrize("field", ["currentPassword", "newPassword"])
@pytest.mark.parametrize(
    "password",
    ["A" * 70 + "a1!", "A" * 66 + "a1!" + "🦊"],
    ids=["um-byte", "multiplos-bytes"],
)
def test_SenhaCom73BytesRetorna400IndicandoOLimite(
    harness: Harness, field: str, password: str
) -> None:
    # TASK-AUTH-017: 73 bytes sao recusados no schema, antes do `bcrypt`, nos dois campos.
    assert len(password.encode("utf-8")) == 73
    body = {"currentPassword": CURRENT, "newPassword": NEW_PASSWORD, field: password}

    response = harness.client.post(
        CHANGE_PATH,
        json=body,
        headers={"Authorization": f"Bearer {harness.session()['accessToken']}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["details"] == {"field": field}
    assert "72 bytes" in response.json()["error"]["message"]
    assert password not in response.text
    assert harness.password_is(CURRENT)


@pytest.mark.parametrize("field", ["currentPassword", "newPassword"])
def test_SenhaAcimaDe72BytesRetorna400SemTruncagem(harness: Harness, field: str) -> None:
    # Criterio 5: 39 caracteres e 74 bytes; os primeiros 72 bytes nao sao aproveitados.
    too_long = "Ab1#" + "ç" * 35
    body = {"currentPassword": CURRENT, "newPassword": NEW_PASSWORD, field: too_long}

    response = harness.client.post(
        CHANGE_PATH,
        json=body,
        headers={"Authorization": f"Bearer {harness.session()['accessToken']}"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}
    assert harness.password_is(CURRENT)


def test_AlteracaoGeraEventoDeAuditoriaSemAsSenhas(harness: Harness, caplog) -> None:
    # Criterio 6 (RN-AUTH-22): evento proprio, com usuario, sessao e correlacao.
    caplog.set_level(logging.DEBUG)
    login = harness.session()
    old_hash = harness.credentials.get_by_id(USER_ID).password_hash
    responses = [
        harness.change(login["accessToken"], "Errada#2026"),
        harness.change(login["accessToken"], CURRENT, **{CORRELATION_ID_HEADER: "corr-032"}),
    ]
    new_hash = harness.credentials.get_by_id(USER_ID).password_hash

    denied, changed = harness.events()
    assert (denied.success, denied.reason) == (False, "invalid_current_password")
    assert (changed.success, changed.user_id, changed.reason) == (True, USER_ID, "password_changed")
    assert changed.session_id is not None
    # Correlacao e recurso em campos proprios do evento (TASK-AUTH-021).
    assert changed.correlation_id == "corr-032"
    assert (changed.resource_type, changed.resource_id) == ("user", USER_ID)
    # A troca obrigatoria do primeiro acesso tem outro evento.
    assert not [
        e
        for e in harness.audit.list_events()
        if e.event_type == AuditEventType.FIRST_ACCESS_PASSWORD_CHANGED
    ]
    for secret in (CURRENT, NEW_PASSWORD, "Errada#2026", old_hash, new_hash):
        assert all(secret not in response.text for response in responses)
        assert all(secret not in repr(event) for event in harness.audit.list_events())
        assert all(secret not in str(event.metadata) for event in harness.audit.list_events())
        assert secret not in caplog.text


def test_DepoisDaAlteracaoASessaoAtualContinuaEAOutraNaoRenova(harness: Harness) -> None:
    # Criterio 7.
    current = harness.session("celular-1")
    other = harness.session("notebook-1")

    harness.change(current["accessToken"], CURRENT)

    headers = {"Authorization": f"Bearer {current['accessToken']}"}
    assert harness.client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert harness.refresh(current["refreshToken"]).status_code == 200
    assert harness.refresh(other["refreshToken"]).status_code == 401
    assert harness.events()[-1].metadata["sessionsRevoked"] == 1


def test_FalhaNoMeioDaConfirmacaoRetorna503EMantemSenhaESessoes(
    harness: Harness, monkeypatch
) -> None:
    # Criterio 8: o hash novo ja foi gravado na transacao quando a revogacao falha.
    current = harness.session("celular-1")
    other = harness.session("notebook-1")

    def falha(*args, **kwargs):
        raise RuntimeError("banco caiu no meio da confirmacao")

    monkeypatch.setattr(PostgresPasswordChangeUnit, "_revoke_other_sessions", falha)

    response = harness.change(current["accessToken"], CURRENT)

    assert response.status_code == 503
    assert _error_code(response) == "SERVICE_UNAVAILABLE"
    assert harness.password_is(CURRENT)
    assert harness.refresh(other["refreshToken"]).status_code == 200
    [event] = harness.events()
    assert (event.success, event.reason) == (False, "confirmation_failed")


def test_SextaAlteracaoEm300SegundosRetorna429(harness: Harness) -> None:
    # Criterio 9: o mesmo limite da TASK-AUTH-039.
    access_token = harness.session()["accessToken"]

    responses = [harness.change(access_token, "Errada#2026") for _ in range(6)]

    assert [r.status_code for r in responses] == [401] * 5 + [429]
    assert _error_code(responses[-1]) == "AUTH_RATE_LIMIT_EXCEEDED"
