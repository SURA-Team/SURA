"""Refresh do AuthService sobre a unidade transacional, nos dois backends e sem sleep."""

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

import auth_api.application.auth_service as auth_service_module
import auth_api.application.token_service as token_service_module
from auth_api.application.auth_service import AuthService
from auth_api.application.directory_user_repository import DirectoryUserRepository
from auth_api.application.ports.user_directory import UserIdentity
from auth_api.application.token_service import JwtTokenService
from auth_api.domain.audit import AuditEventType
from auth_api.domain.refresh_token import RefreshTokenStatus
from auth_api.domain.session import SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.clients import InMemoryUserDirectory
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
    PostgresCredentialRepository,
    PostgresDeviceRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    build_session_refresh_unit,
)
from auth_api.settings import AuthSettings

T0 = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
USER_ID = "user-001"
EMAIL = "alice@sura.local"
IDENTIFICADOR = "ident-opaco-1"
BACKENDS = ["memoria", "postgres"]
TERMINAIS = {SessionStatus.LOGGED_OUT, SessionStatus.REVOKED}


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

    def revoke_user(self, user_id: str, reason: str):
        return self.inner.revoke_user(user_id, reason)


@dataclass
class Ctx:
    service: AuthService
    clock: MutableClock
    sessions: Any
    refresh: Any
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

    def sessao_do_access(self, access_token: str, at: datetime) -> str:
        return self.token_service.validate_access_token(access_token, current_time=at)["session_id"]

    def autentica(self, access_token: str) -> bool:
        return self.service.get_authenticated_context(access_token) is not None

    def tipos_de_evento(self) -> list[AuditEventType]:
        return [evento.event_type for evento in self.audit.list_events()]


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
    factory = None

    if backend == "memoria":
        users: Any = InMemoryUserRepository([user])
        devices: Any = InMemoryDeviceRepository()
        sessions: Any = InMemorySessionRepository()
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
        users = DirectoryUserRepository(
            InMemoryUserDirectory([UserIdentity(USER_ID, EMAIL, "active")]),
            PostgresCredentialRepository(factory),
        )
        users.save(user)
        devices = PostgresDeviceRepository(factory)
        sessions = PostgresSessionRepository(factory)
        refresh = PostgresRefreshTokenRepository(factory)

    token_service = JwtTokenService(settings=settings, refresh_token_repository=refresh)
    gate = Gate(build_session_refresh_unit(sessions, refresh, clock=clock))
    audit = InMemoryAuditRepository()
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

    return Ctx(service, clock, sessions, refresh, token_service, audit, gate, factory)


@pytest.fixture(params=BACKENDS)
def ctx(request) -> Ctx:
    return build_ctx(request.param)


def login(ctx: Ctx) -> dict[str, Any]:
    response = ctx.service.login(EMAIL, "senha", IDENTIFICADOR)

    assert response["success"] is True

    return response["data"]


def em(segundos: int) -> datetime:
    return T0 + timedelta(seconds=segundos)


def segundos_do_ramo(ramo: str) -> int:
    return 600 if ramo == "S0" else 1800


# --------------------------------------------------------------------------------------
# S0 ou S1 nas bordas: o servico entrega o material da sessao que a unidade escolheu
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("AtividadeEm", "RefreshEm", "CriaS1"),
    [
        pytest.param(None, 1799, False, id="1799-inatividade-mantem-S0"),
        pytest.param(None, 1800, True, id="1800-inatividade-cria-S1"),
        pytest.param(43189, 43199, False, id="43199-teto-mantem-S0"),
        pytest.param(43190, 43200, True, id="43200-teto-cria-S1"),
    ],
)
def test_RefreshNasBordasMantemS0OuCriaS1ComNovoAccess(
    ctx: Ctx,
    AtividadeEm: int | None,
    RefreshEm: int,
    CriaS1: bool,
) -> None:
    dados = login(ctx)
    s0 = ctx.sessao_do_access(dados["access_token"], T0)
    r0 = ctx.token_por_bruto(dados["refresh_token"])

    if AtividadeEm is not None:
        ctx.sessions.update_last_activity(s0, em(AtividadeEm))

    ctx.clock.current = em(RefreshEm)

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is True
    novo = resposta["data"]
    alvo = ctx.sessao_do_access(novo["access_token"], ctx.clock.current)
    sessoes = {s.session_id: s for s in ctx.todas_sessoes()}
    replacement = ctx.token_por_bruto(novo["refresh_token"])

    assert ctx.autentica(novo["access_token"])
    assert replacement.session_id == alvo
    assert replacement.device_id == r0.device_id
    assert ctx.token_por_bruto(dados["refresh_token"]).replaced_by_token_id == replacement.refresh_token_id

    if CriaS1:
        assert alvo != s0
        assert sessoes[s0].status == SessionStatus.EXPIRED
        assert sessoes[alvo].started_at == ctx.clock.current
        assert sessoes[alvo].expires_at == ctx.clock.current + timedelta(seconds=43200)
        assert sessoes[alvo].device_id == r0.device_id
    else:
        # A mesma sessao: a inatividade avanca e o teto nao se move.
        assert alvo == s0
        assert sessoes[s0].last_activity_at == ctx.clock.current
        assert sessoes[s0].expires_at == T0 + timedelta(seconds=43200)


def test_ExpiracaoConcorrenteEntrePreValidacaoEUnidadeTerminaEmS1(ctx: Ctx) -> None:
    # A pre-validacao ve S0 valida; antes da unidade, outra operacao a expira.
    dados = login(ctx)
    s0 = ctx.sessao_do_access(dados["access_token"], T0)
    ctx.clock.current = em(1799)

    def expirar_s0() -> None:
        ctx.clock.current = em(1800)
        assert ctx.sessions.mark_expired_if_due(s0, ctx.clock.current) is True

    ctx.gate.before = expirar_s0

    resposta = ctx.service.refresh(dados["refresh_token"])

    assert resposta["success"] is True
    alvo = ctx.sessao_do_access(resposta["data"]["access_token"], ctx.clock.current)
    sessoes = {s.session_id: s for s in ctx.todas_sessoes()}

    assert alvo != s0
    assert sessoes[s0].status == SessionStatus.EXPIRED
    assert sessoes[alvo].status == SessionStatus.ACTIVE
    assert ctx.token_por_bruto(dados["refresh_token"]).status == RefreshTokenStatus.ROTATED
    # A transicao foi da outra operacao: o refresh nao emite um segundo SessionExpired.
    assert AuditEventType.SESSION_EXPIRED not in ctx.tipos_de_evento()


# --------------------------------------------------------------------------------------
# revoke_device x refresh
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RevokeDevicePrimeiroDepoisORefreshPausadoNegaESemCriarSessao(ctx: Ctx, Ramo: str) -> None:
    dados = login(ctx)
    ctx.clock.current = em(segundos_do_ramo(Ramo))
    ctx.gate.before = lambda: ctx.service.revoke_device(USER_ID, IDENTIFICADOR, reason="manual")

    resposta = ctx.service.refresh(dados["refresh_token"])

    # revoked_at foi commitado antes da unidade: ela rele, nega e nao cria S1.
    assert resposta["success"] is False
    assert len(ctx.todas_sessoes()) == 1
    assert [t.status for t in ctx.todos_tokens()] == [RefreshTokenStatus.REVOKED]
    assert not ctx.autentica(dados["access_token"])


@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RefreshPrimeiroDepoisRevokeDeviceAlcancaSessaoEToken(ctx: Ctx, Ramo: str) -> None:
    dados = login(ctx)
    ctx.clock.current = em(segundos_do_ramo(Ramo))
    novo = ctx.service.refresh(dados["refresh_token"])["data"]

    assert ctx.autentica(novo["access_token"])
    assert len(ctx.todas_sessoes()) == (1 if Ramo == "S0" else 2)

    assert ctx.service.revoke_device(USER_ID, IDENTIFICADOR, reason="manual").found is True
    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert all(not s.is_active(ctx.clock.current) for s in ctx.todas_sessoes())
    assert ctx.service.refresh(novo["refresh_token"])["success"] is False


# --------------------------------------------------------------------------------------
# revoke_user x refresh, nas duas ordens, em uma unica transacao (TASK-AUTH-031)
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RevokeUserPrimeiroDepoisORefreshPausadoNegaESemCriarSessao(ctx: Ctx, Ramo: str) -> None:
    dados = login(ctx)
    ctx.clock.current = em(segundos_do_ramo(Ramo))
    ctx.gate.before = lambda: ctx.service.revoke_user(USER_ID, reason="user_inactivated")

    resposta = ctx.service.refresh(dados["refresh_token"])

    # Em S1 a sessao ja venceu por tempo: o refresh token revogado impede a sucessora.
    assert resposta["success"] is False
    assert len(ctx.todas_sessoes()) == 1
    assert [t.status for t in ctx.todos_tokens()] == [RefreshTokenStatus.REVOKED]
    assert not ctx.autentica(dados["access_token"])


def test_FalhaNaRevogacaoDosTokensDesfazARevogacaoDasSessoes(monkeypatch: pytest.MonkeyPatch) -> None:
    ctx = build_ctx("postgres")
    dados = login(ctx)

    def falhar_no_update_dos_tokens(conn, cursor, statement, *args) -> None:
        if statement.lstrip().upper().startswith("UPDATE REFRESH_TOKENS"):
            raise RuntimeError("falha injetada: refresh tokens")

    event.listen(ctx.factory.kw["bind"], "before_cursor_execute", falhar_no_update_dos_tokens)

    with pytest.raises(RuntimeError, match="falha injetada"):
        ctx.service.revoke_user(USER_ID, reason="user_inactivated")

    event.remove(ctx.factory.kw["bind"], "before_cursor_execute", falhar_no_update_dos_tokens)

    # Nada foi confirmado: a sessao continua ativa, o token tambem, e nao ha auditoria de sucesso.
    assert [s.status for s in ctx.todas_sessoes()] == [SessionStatus.ACTIVE]
    assert [t.status for t in ctx.todos_tokens()] == [RefreshTokenStatus.ACTIVE]
    assert AuditEventType.USER_SESSIONS_REVOKED not in ctx.tipos_de_evento()
    assert ctx.autentica(dados["access_token"])


@pytest.mark.parametrize("Ramo", ["S0", "S1"])
def test_RevokeUserSequencialAlcancaASessaoEOTokenCriadosPeloRefresh(ctx: Ctx, Ramo: str) -> None:
    dados = login(ctx)
    ctx.clock.current = em(segundos_do_ramo(Ramo))
    novo = ctx.service.refresh(dados["refresh_token"])["data"]

    assert ctx.autentica(novo["access_token"])

    revogacao = ctx.service.revoke_user(USER_ID, reason="password_reset")

    assert revogacao.sessions_revoked >= 1
    assert not ctx.autentica(novo["access_token"])
    assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert all(not s.is_active(ctx.clock.current) for s in ctx.todas_sessoes())
    assert ctx.service.refresh(novo["refresh_token"])["success"] is False


# --------------------------------------------------------------------------------------
# logout / revoke_session x refresh, nas duas ordens
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Encerramento", ["logout", "revoke_session"])
@pytest.mark.parametrize("Ordem", ["encerramento_primeiro", "refresh_primeiro"])
def test_EncerramentoDaSessaoXRefreshNasDuasOrdens(ctx: Ctx, Encerramento: str, Ordem: str) -> None:
    dados = login(ctx)
    s0 = ctx.sessao_do_access(dados["access_token"], T0)
    ctx.clock.current = em(600)

    def encerrar(access_token: str) -> None:
        if Encerramento == "logout":
            ctx.service.logout(ctx.service.get_authenticated_context(access_token))
        else:
            ctx.service.revoke_session(s0, reason="manual")

    if Ordem == "encerramento_primeiro":
        ctx.gate.before = lambda: encerrar(dados["access_token"])

        assert ctx.service.refresh(dados["refresh_token"])["success"] is False
    else:
        novo = ctx.service.refresh(dados["refresh_token"])["data"]
        encerrar(novo["access_token"])

        assert not ctx.autentica(novo["access_token"])
        assert ctx.token_por_bruto(novo["refresh_token"]).status == RefreshTokenStatus.REVOKED

    sessoes = ctx.todas_sessoes()

    assert len(sessoes) == 1
    assert sessoes[0].status in TERMINAIS
    assert all(t.status != RefreshTokenStatus.ACTIVE for t in ctx.todos_tokens())


# --------------------------------------------------------------------------------------
# Material da resposta produzido ANTES do commit
# --------------------------------------------------------------------------------------

ALVOS_DE_FALHA: dict[str, Callable[[Ctx], tuple[Any, str]]] = {
    "access": lambda ctx: (ctx.token_service, "generate_access_token"),
    "refresh": lambda ctx: (ctx.token_service, "generate_refresh_token"),
    "hash": lambda ctx: (ctx.token_service, "hash_refresh_token"),
    "aleatoriedade": lambda ctx: (token_service_module.secrets, "token_urlsafe"),
    "replacement": lambda ctx: (auth_service_module.RefreshToken, "create"),
}


def _armar_falha(ctx: Ctx, monkeypatch: pytest.MonkeyPatch, Falha: str) -> None:
    """Faz a etapa falhar somente depois da pre-validacao, dentro da unidade."""

    alvo, nome = ALVOS_DE_FALHA[Falha](ctx)
    original = getattr(alvo, nome)

    def falhar_quando_armado(*args, **kwargs):
        if ctx.armed["v"]:
            raise RuntimeError(f"falha injetada: {Falha}")

        return original(*args, **kwargs)

    substituto = staticmethod(falhar_quando_armado) if Falha == "replacement" else falhar_quando_armado
    monkeypatch.setattr(alvo, nome, substituto)
    ctx.gate.before = lambda: ctx.armed.__setitem__("v", True)


@pytest.mark.parametrize("Ramo", ["S0", "S1"])
@pytest.mark.parametrize("Falha", list(ALVOS_DE_FALHA))
def test_FalhaNaGeracaoDoMaterialDesfazTudoEORefreshPodeSerRepetido(
    ctx: Ctx,
    Ramo: str,
    Falha: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dados = login(ctx)
    ctx.clock.current = em(segundos_do_ramo(Ramo))
    sessao_original = ctx.todas_sessoes()[0]
    _armar_falha(ctx, monkeypatch, Falha)

    # A falha sobe como erro de servidor, e nao como falha de autenticacao.
    with pytest.raises(RuntimeError, match="falha injetada"):
        ctx.service.refresh(dados["refresh_token"])

    # R0 nao foi consumido e S0 nao foi expirada nem renovada pela tentativa abortada.
    tokens = ctx.todos_tokens()
    sessoes = ctx.todas_sessoes()

    assert [(t.status, t.replaced_by_token_id) for t in tokens] == [(RefreshTokenStatus.ACTIVE, None)]
    assert [(s.status, s.last_activity_at) for s in sessoes] == [
        (SessionStatus.ACTIVE, sessao_original.last_activity_at)
    ]
    assert AuditEventType.TOKEN_REFRESH_SUCCEEDED not in ctx.tipos_de_evento()
    assert AuditEventType.SESSION_EXPIRED not in ctx.tipos_de_evento()

    ctx.armed["v"] = False

    assert ctx.service.refresh(dados["refresh_token"])["success"] is True


@pytest.mark.parametrize(
    ("Decisao", "Ramo"),
    [pytest.param(1500, "S0", id="S0"), pytest.param(2400, "S1", id="S1")],
)
def test_TodoOMaterialDaRenovacaoUsaODecisionNowEATtlCompleto(ctx: Ctx, Decisao: int, Ramo: str) -> None:
    dados = login(ctx)
    s0 = ctx.sessao_do_access(dados["access_token"], T0)
    ctx.clock.current = em(600)
    decisao = em(Decisao)

    def esperar_ate_a_decisao() -> None:
        ctx.clock.current = decisao

    ctx.gate.before = esperar_ate_a_decisao

    novo = ctx.service.refresh(dados["refresh_token"])["data"]
    registro = ctx.token_por_bruto(novo["refresh_token"])
    access = ctx.token_service.validate_access_token(novo["access_token"], current_time=decisao)
    refresh_payload = ctx.token_service.decode_refresh_token_payload(novo["refresh_token"], current_time=decisao)

    # Registro persistido e tokens assinados representam os mesmos instantes.
    assert novo["refresh_expires_in"] == 604800
    assert (registro.issued_at, registro.expires_at) == (decisao, decisao + timedelta(seconds=604800))
    assert (access["iat"], access["exp"]) == (int(decisao.timestamp()), int(decisao.timestamp()) + 900)
    assert (refresh_payload["iat"], refresh_payload["exp"]) == (
        int(decisao.timestamp()),
        int(decisao.timestamp()) + 604800,
    )

    if Ramo == "S1":
        s1 = next(s for s in ctx.todas_sessoes() if s.session_id != s0)

        assert (s1.started_at, s1.last_activity_at) == (decisao, decisao)
        assert s1.expires_at == decisao + timedelta(seconds=43200)


# --------------------------------------------------------------------------------------
# Disputa sobre sessao vencida e contencao de reuse atravessando sessoes
# --------------------------------------------------------------------------------------


def test_DuasRenovacoesConcorrentesSobreSessaoVencidaTemUmaVencedoraEUmSessionExpired() -> None:
    ctx = build_ctx("memoria")
    dados = login(ctx)
    ctx.clock.current = em(1800)
    # As duas requisicoes passam pela pre-validacao e so entao disputam a unidade.
    ctx.gate.barrier = Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:
        respostas = list(executor.map(lambda _: ctx.service.refresh(dados["refresh_token"]), range(2)))

    vencedoras = [r for r in respostas if r["success"] is True]
    tipos = ctx.tipos_de_evento()
    sessoes = ctx.todas_sessoes()
    ativos = [t for t in ctx.todos_tokens() if t.status == RefreshTokenStatus.ACTIVE]

    assert len(vencedoras) == 1
    assert len(sessoes) == 2
    # Perder a disputa nao e reuse: R0 fica ROTATED e nenhuma sessao e comprometida.
    assert ctx.token_por_bruto(dados["refresh_token"]).status == RefreshTokenStatus.ROTATED
    assert all(s.status != SessionStatus.COMPROMISED for s in sessoes)
    assert [t.refresh_token_id for t in ativos] == [
        ctx.token_por_bruto(vencedoras[0]["data"]["refresh_token"]).refresh_token_id
    ]
    assert tipos.count(AuditEventType.SESSION_EXPIRED) == 1
    # Um SessionCreated e do login; o outro, unico, e o da S1 da vencedora.
    assert tipos.count(AuditEventType.SESSION_CREATED) == 2
    assert tipos.count(AuditEventType.TOKEN_REFRESH_SUCCEEDED) == 1


def test_ReuseContemACadeiaEntreSessoesSemAfetarSessaoIndependente(ctx: Ctx) -> None:
    cadeia = login(ctx)
    independente = login(ctx)
    r0 = cadeia["refresh_token"]

    # Cadeia R0/S0 -> R1/S1 -> R2/S2 sobre sessoes vencidas; a independente segue viva.
    ctx.clock.current = em(1000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    ctx.clock.current = em(1800)
    r1 = ctx.service.refresh(r0)["data"]
    ctx.clock.current = em(2000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    ctx.clock.current = em(3000)
    independente = ctx.service.refresh(independente["refresh_token"])["data"]
    ctx.clock.current = em(3600)
    r2 = ctx.service.refresh(r1["refresh_token"])["data"]

    assert len(ctx.todas_sessoes()) == 4
    assert ctx.autentica(r2["access_token"])

    assert ctx.service.refresh(r0)["success"] is False

    assert ctx.token_por_bruto(r0).status == RefreshTokenStatus.REUSED
    assert len([s for s in ctx.todas_sessoes() if s.status == SessionStatus.COMPROMISED]) == 3
    assert not ctx.autentica(r2["access_token"])
    assert ctx.token_por_bruto(r2["refresh_token"]).status == RefreshTokenStatus.REVOKED
    assert ctx.service.refresh(r2["refresh_token"])["success"] is False

    # A sessao independente: o access AINDA autentica e o refresh AINDA renova.
    assert ctx.autentica(independente["access_token"])
    renovada = ctx.service.refresh(independente["refresh_token"])

    assert renovada["success"] is True
    assert ctx.autentica(renovada["data"]["access_token"])
