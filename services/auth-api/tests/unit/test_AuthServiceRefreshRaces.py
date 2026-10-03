"""Refresh x revogacoes, emissao de tokens antes do commit e SessionExpired concorrente.

Cada cenario roda em memoria e no backend de teste PostgreSQL (SQLite). O SQLite nao
reproduz os locks de linha: as duas ordens de linearizacao sao exercitadas de forma
deterministica, sem sleep, pausando o refresh DEPOIS da pre-validacao e ANTES da unidade
transacional (o ponto em que a revogacao reportada se intercalava). O bloqueio real
continua sendo gate em PostgreSQL 16.
"""

from __future__ import annotations

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from threading import Barrier
from typing import Any

import pytest
from sqlalchemy import event, select
from sqlalchemy.pool import StaticPool

from auth_api.application.auth_service import AuthService
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.database.models import RefreshTokenModel, SessionModel
from auth_api.infrastructure.repositories import (
    InMemoryAuditRepository,
    InMemoryDeviceRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    InMemoryUserRepository,
    PostgresDeviceRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
    build_session_refresh_unit,
)
from auth_api.settings import AuthSettings

T0 = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
USER_ID = "user-001"
EMAIL = "alice@sura.local"
IDENTIFICADOR = "ident-opaco-1"
BACKENDS = ["memoria", "postgres"]


class MutableClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def __call__(self) -> datetime:
        return self.current


class SenhaSempreValida:
    def verify_password(self, plain_password: str, stored_password_hash: str) -> bool:
        del plain_password, stored_password_hash

        return True

    def hash_password(self, plain_password: str) -> str:
        return f"hash-{plain_password}"


class Gate:
    """Pausa o refresh entre a pre-validacao e a unidade transacional."""

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.before: Callable[[], None] | None = None
        self.barrier: Barrier | None = None

    def refresh(self, request):
        if self.barrier is not None:
            self.barrier.wait(timeout=10)

        callback, self.before = self.before, None

        if callback is not None:
            callback()

        return self.inner.refresh(request)


@dataclass
class Ctx:
    service: AuthService
    clock: MutableClock
    sessions: Any
    refresh: Any
    devices: Any
    token_service: JwtTokenService
    audit: InMemoryAuditRepository
    gate: Gate
    factory: Any = None
    armed: dict[str, bool] = field(default_factory=lambda: {"v": False})

    def todas_sessoes(self) -> list[Any]:
        if self.factory is None:
            return list(self.sessions._sessions_by_id.values())

        with self.factory() as db:
            return [
                m.to_domain(
                    inactivity_timeout_seconds=self.sessions.inactivity_timeout_seconds,
                    absolute_timeout_seconds=self.sessions.absolute_timeout_seconds,
                )
                for m in db.scalars(select(SessionModel)).all()
            ]

    def todos_tokens(self) -> list[Any]:
        if self.factory is None:
            return list(self.refresh._tokens_by_id.values())

        with self.factory() as db:
            return [m.to_domain() for m in db.scalars(select(RefreshTokenModel)).all()]

    def token_por_bruto(self, refresh_bruto: str):
        return self.refresh.find_by_hash(self.token_service.hash_refresh_token(refresh_bruto))

    def autentica(self, access_token: str) -> bool:
        return self.service.get_authenticated_context(access_token) is not None


def build_ctx(backend: str) -> Ctx:
    settings = AuthSettings()
    clock = MutableClock(T0)
    user = User(
        user_id=USER_ID,
        email=EMAIL,
        password_hash="hash-original",
        status=UserStatus.ACTIVE,
        roles=("OPERADOR",),
    )
    audit = InMemoryAuditRepository()
    factory = None

    if backend == "memoria":
        users: Any = InMemoryUserRepository([user])
        devices: Any = InMemoryDeviceRepository()
        sessions: Any = InMemorySessionRepository(
            inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
            absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
        )
        refresh: Any = InMemoryRefreshTokenRepository()
    else:
        engine = create_database_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(engine, "connect")
        def _fk(dbapi_connection, _) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(engine)
        factory = create_session_factory(engine)
        users = PostgresUserRepository(factory)
        users.save(user)
        devices = PostgresDeviceRepository(factory)
        sessions = PostgresSessionRepository(
            factory,
            inactivity_timeout_seconds=settings.session_inactivity_timeout_seconds,
            absolute_timeout_seconds=settings.session_absolute_timeout_seconds,
        )
        refresh = PostgresRefreshTokenRepository(factory)

    token_service = JwtTokenService(settings=settings, refresh_token_repository=refresh)
    unit = build_session_refresh_unit(sessions, refresh, clock=clock, device_repository=devices)
    gate = Gate(unit)
    service = AuthService(
        users,
        SenhaSempreValida(),
        token_service,
        settings=settings,
        session_repository=sessions,
        refresh_token_repository=refresh,
        device_repository=devices,
        session_refresh_unit=gate,
        audit_repository=audit,
        clock=clock,
    )

    return Ctx(
        service, clock, sessions, refresh, devices, token_service, audit, gate, factory
    )


def login(ctx: Ctx) -> dict[str, Any]:
    response = ctx.service.login(EMAIL, "senha", IDENTIFICADOR)

    assert response["success"] is True

    return response["data"]


def segundos_do_ramo(ramo: str) -> int:
    return 600 if ramo == "S0" else 1800


# --------------------------------------------------------------------------------------
# revoke_device x refresh
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RevokeDevicePrimeiroDepoisORefreshPausadoNegaESemCriarSessao(Backend: str, Ramo: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))
    ctx.gate.before = lambda: ctx.service.revoke_device(USER_ID, IDENTIFICADOR, reason="manual")

    resposta = ctx.service.refresh(dados["refresh_token"])

    # revoked_at foi commitado antes da unidade: ela relê, nega, e nao cria S1.
    assert resposta["success"] is False
    assert len(ctx.todas_sessoes()) == 1
    assert len(ctx.todos_tokens()) == 1
    assert ctx.todos_tokens()[0].status == RefreshTokenStatus.REVOKED
    assert not ctx.autentica(dados["access_token"])


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RefreshPrimeiroDepoisRevokeDeviceAlcancaSessaoEToken(Backend: str, Ramo: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is True
    novo = resposta["data"]
    assert ctx.autentica(novo["access_token"])
    assert len(ctx.todas_sessoes()) == (1 if Ramo == "S0" else 2)

    revogacao = ctx.service.revoke_device(USER_ID, IDENTIFICADOR, reason="manual")

    # Depois que a revogacao retorna, nada que o refresh criou continua utilizavel.
    assert revogacao.found is True
    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert all(not s.is_active(ctx.clock.current) for s in ctx.todas_sessoes())
    assert ctx.service.refresh(novo["refresh_token"])["success"] is False


# --------------------------------------------------------------------------------------
# revoke_user sequencial depois de um refresh. A concorrencia entre refresh e
# revogacao global por usuario nao faz parte do escopo desta task.
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RevokeUserSequencialAlcancaASessaoEOTokenCriadosPeloRefresh(Backend: str, Ramo: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is True
    novo = resposta["data"]
    assert ctx.autentica(novo["access_token"])

    revogacao = ctx.service.revoke_user(USER_ID, reason="password_reset")

    assert revogacao.found is True
    assert revogacao.sessions_revoked >= 1
    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert all(not s.is_active(ctx.clock.current) for s in ctx.todas_sessoes())
    assert ctx.service.refresh(novo["refresh_token"])["success"] is False


# --------------------------------------------------------------------------------------
# logout / revoke_session: a nova ordem de locks nao introduziu regressao
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Backend", BACKENDS)
def test_LogoutPrimeiroDepoisORefreshPausadoNegaESemCriarSessao(Backend: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=600)
    contexto = ctx.service.get_authenticated_context(dados["access_token"])
    ctx.gate.before = lambda: ctx.service.logout(contexto)

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is False
    assert len(ctx.todas_sessoes()) == 1
    assert ctx.todas_sessoes()[0].status == SessionStatus.LOGGED_OUT
    assert all(t.status != RefreshTokenStatus.ACTIVE for t in ctx.todos_tokens())


@pytest.mark.parametrize("Backend", BACKENDS)
def test_RefreshPrimeiroDepoisLogoutDaSessaoRenovadaRevogaOSucessor(Backend: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=600)
    novo = ctx.service.refresh(dados["refresh_token"])["data"]
    contexto = ctx.service.get_authenticated_context(novo["access_token"])

    assert ctx.service.logout(contexto)["success"] is True
    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ordem", ["revoke_primeiro", "refresh_primeiro"])
def test_RevokeSessionXRefreshNasDuasOrdens(Backend: str, Ordem: str) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=600)
    sessao_id = ctx.todas_sessoes()[0].session_id

    if Ordem == "revoke_primeiro":
        ctx.gate.before = lambda: ctx.service.revoke_session(sessao_id, reason="manual")
        resposta = ctx.service.refresh(dados["refresh_token"])

        assert resposta["success"] is False
        assert len(ctx.todas_sessoes()) == 1

        return

    novo = ctx.service.refresh(dados["refresh_token"])["data"]
    ctx.service.revoke_session(sessao_id, reason="manual")

    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED


# --------------------------------------------------------------------------------------
# Material da resposta produzido ANTES do commit
# --------------------------------------------------------------------------------------


def _armar_falha(ctx: Ctx, Falha: str) -> None:
    """Faz a geracao falhar somente depois da pre-validacao, dentro da unidade."""

    servico = ctx.token_service

    def envolver(nome: str, ativa: bool) -> None:
        original = getattr(servico, nome)

        def wrapper(*args, **kwargs):
            if ativa and ctx.armed["v"]:
                raise RuntimeError(f"falha injetada em {nome}")

            return original(*args, **kwargs)

        setattr(servico, nome, wrapper)

    envolver("generate_access_token", Falha == "access")
    envolver("generate_refresh_token", Falha == "refresh")
    envolver("hash_refresh_token", Falha == "hash")
    ctx.gate.before = lambda: ctx.armed.__setitem__("v", True)


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
@pytest.mark.parametrize("Falha", ["access", "refresh", "hash"])
def test_FalhaNaGeracaoDoMaterialDesfazTudoEORefreshPodeSerRepetido(
    Backend: str,
    Ramo: str,
    Falha: str,
) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))
    sessao_original = ctx.todas_sessoes()[0]
    _armar_falha(ctx, Falha)

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is False
    # R0 NAO foi consumido: continua ACTIVE, sem R1, sem S1, e S0 NAO foi expirada por
    # uma tentativa abortada.
    tokens = ctx.todos_tokens()
    sessoes = ctx.todas_sessoes()
    assert len(tokens) == 1
    assert tokens[0].status == RefreshTokenStatus.ACTIVE
    assert tokens[0].replaced_by_token_id is None
    assert len(sessoes) == 1
    assert sessoes[0].status == SessionStatus.ACTIVE
    assert sessoes[0].last_activity_at == sessao_original.last_activity_at
    # Nenhuma auditoria de sucesso foi emitida.
    tipos = {evento.event_type for evento in ctx.audit.list_events()}
    assert AuditEventType.TOKEN_REFRESH_SUCCEEDED not in tipos
    assert AuditEventType.SESSION_EXPIRED not in tipos

    # Desarmada a falha, a repeticao com o mesmo refresh token funciona.
    ctx.armed["v"] = False
    repeticao = ctx.service.refresh(dados["refresh_token"])

    assert repeticao["success"] is True


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize(
    ("Preparo", "Decisao", "Ramo"),
    [(600, 1500, "S0"), (600, 2400, "S1")],
)
def test_TodoOMaterialDaRenovacaoUsaODecisionNowEATtlCompleto(
    Backend: str,
    Preparo: int,
    Decisao: int,
    Ramo: str,
) -> None:
    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=Preparo)
    decisao = T0 + timedelta(seconds=Decisao)

    def avancar_relogio() -> None:
        # A requisicao ficou esperando: o relogio ja esta em `Decisao` quando a unidade decide.
        ctx.clock.current = decisao

    ctx.gate.before = avancar_relogio

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is True
    novo = resposta["data"]
    registro = ctx.token_por_bruto(novo["refresh_token"])
    access = ctx.token_service.validate_access_token(novo["access_token"], current_time=decisao)
    refresh_payload = ctx.token_service.decode_refresh_token_payload(
        novo["refresh_token"],
        current_time=decisao,
    )

    assert novo["refresh_expires_in"] == 604800
    # Registro persistido e tokens assinados representam os mesmos instantes.
    assert registro.issued_at == decisao
    assert registro.expires_at == decisao + timedelta(seconds=604800)
    assert access["iat"] == int(decisao.timestamp())
    assert access["exp"] == int(decisao.timestamp()) + 900
    assert refresh_payload["iat"] == int(decisao.timestamp())
    assert refresh_payload["exp"] == int(decisao.timestamp()) + 604800

    if Ramo == "S1":
        nova_sessao = next(s for s in ctx.todas_sessoes() if s.session_id != dados_sessao(ctx, dados))
        assert nova_sessao.started_at == decisao
        assert nova_sessao.last_activity_at == decisao
        assert nova_sessao.expires_at == decisao + timedelta(seconds=43200)


def dados_sessao(ctx: Ctx, dados: dict[str, Any]) -> str:
    payload = ctx.token_service.validate_access_token(dados["access_token"], current_time=T0)

    return payload["session_id"]


# --------------------------------------------------------------------------------------
# SessionExpired concorrente
# --------------------------------------------------------------------------------------


def test_DuasUnidadesConcorrentesSobreSessaoVencidaEmitemExatamenteUmSessionExpired() -> None:
    ctx = build_ctx("memoria")
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=1800)
    # As duas requisicoes passam pela pre-validacao e so entao disputam a unidade.
    ctx.gate.barrier = Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        respostas = list(
            executor.map(lambda _: ctx.service.refresh(dados["refresh_token"]), range(2))
        )

    vencedoras = [r for r in respostas if r["success"] is True]
    tipos = [evento.event_type for evento in ctx.audit.list_events()]

    assert len(vencedoras) == 1
    assert len(ctx.todas_sessoes()) == 2
    # Apenas a rotacao vencedora cria S1 e persiste um replacement.
    assert len([t for t in ctx.todos_tokens() if t.status == RefreshTokenStatus.ACTIVE]) == 1
    assert tipos.count(AuditEventType.SESSION_EXPIRED) == 1
    # Um SessionCreated e do login; o segundo, unico, e o da sessao S1 do refresh vencedor.
    assert tipos.count(AuditEventType.SESSION_CREATED) == 2
    assert tipos.count(AuditEventType.TOKEN_REFRESH_SUCCEEDED) == 1


# --------------------------------------------------------------------------------------
# Sessao independente apos a contencao de reuse
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Backend", BACKENDS)
def test_SessaoIndependenteDoMesmoUsuarioEDeviceContinuaAutenticandoERenovandoAposReuse(
    Backend: str,
) -> None:
    ctx = build_ctx(Backend)
    cadeia = login(ctx)
    independente = login(ctx)
    r0 = cadeia["refresh_token"]

    def em(segundos: int) -> None:
        ctx.clock.current = T0 + timedelta(seconds=segundos)

    # A sessao independente se mantem viva com atividade a cada menos de 1800 s.
    em(1000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    # Cadeia R0/S0 -> R1/S1 -> R2/S2, cada passo sobre sessao vencida por inatividade.
    em(1800)
    r1 = ctx.service.refresh(r0)["data"]
    em(2000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    em(3000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    em(3600)
    r2 = ctx.service.refresh(r1["refresh_token"])["data"]

    assert len(ctx.todas_sessoes()) == 4
    assert ctx.autentica(r2["access_token"])

    # Replay de R0: reuse. A cadeia inteira e contida.
    replay = ctx.service.refresh(r0)

    assert replay["success"] is False
    sessoes_da_cadeia = [
        s for s in ctx.todas_sessoes() if s.status == SessionStatus.COMPROMISED
    ]
    assert len(sessoes_da_cadeia) == 3
    assert not ctx.autentica(r2["access_token"])
    assert ctx.token_por_bruto(r2["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert ctx.service.refresh(r2["refresh_token"])["success"] is False

    # A sessao independente nao foi afetada: o access AINDA autentica e o refresh AINDA renova.
    assert ctx.autentica(independente["access_token"])
    renovada = ctx.service.refresh(independente["refresh_token"])

    assert renovada["success"] is True
    assert ctx.autentica(renovada["data"]["access_token"])


# --------------------------------------------------------------------------------------
# Falhas locais adicionais antes do commit
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_FalhaDeAleatoriedadeDoRefreshBrutoDesfazTudo(
    Backend: str,
    Ramo: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import auth_api.application.token_service as token_service_module

    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))
    original = token_service_module.secrets.token_urlsafe

    def aleatoriedade_falha(*args, **kwargs):
        if ctx.armed["v"]:
            raise RuntimeError("falha injetada de aleatoriedade")

        return original(*args, **kwargs)

    monkeypatch.setattr(token_service_module.secrets, "token_urlsafe", aleatoriedade_falha)
    ctx.gate.before = lambda: ctx.armed.__setitem__("v", True)

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is False
    assert [t.status for t in ctx.todos_tokens()] == [RefreshTokenStatus.ACTIVE]
    assert [s.status for s in ctx.todas_sessoes()] == [SessionStatus.ACTIVE]


@pytest.mark.parametrize("Backend", BACKENDS)
@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_FalhaNaConstrucaoDoReplacementDesfazTudo(
    Backend: str,
    Ramo: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import auth_api.application.auth_service as auth_service_module

    ctx = build_ctx(Backend)
    dados = login(ctx)
    ctx.clock.current = T0 + timedelta(seconds=segundos_do_ramo(Ramo))
    original = auth_service_module.RefreshToken.create

    def create_que_falha(*args, **kwargs):
        if ctx.armed["v"]:
            raise RuntimeError("falha injetada na construcao do replacement")

        return original(*args, **kwargs)

    monkeypatch.setattr(auth_service_module.RefreshToken, "create", staticmethod(create_que_falha))
    ctx.gate.before = lambda: ctx.armed.__setitem__("v", True)

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is False
    assert [t.status for t in ctx.todos_tokens()] == [RefreshTokenStatus.ACTIVE]
    assert [s.status for s in ctx.todas_sessoes()] == [SessionStatus.ACTIVE]
