"""Unidade transacional do refresh de sessao (TASK-AUTH-015).

Os mesmos cenarios rodam contra a unidade em memoria e contra a unidade PostgreSQL. No
SQLite das fixtures o `PRAGMA foreign_keys=ON` reproduz o enforcement de FK do
PostgreSQL, mas NAO reproduz `SELECT ... FOR SHARE / FOR NO KEY UPDATE`: a semantica de
lock real continua sendo um gate separado em PostgreSQL 16.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from itertools import count
from threading import Barrier, Lock
from typing import Any

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.pool import StaticPool

from auth_api.application.ports.session_refresh_unit import (
    RefreshArtifacts,
    RefreshTarget,
    SessionRefreshOutcome,
    SessionRefreshRequest,
)
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
    build_session_refresh_unit,
)

T0 = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
USER_ID = "user-001"


class MutableClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def __call__(self) -> datetime:
        return self.current


class StepClock:
    """Cada leitura devolve um instante distinto: permite saber QUEM escreveu."""

    def __init__(self, base: datetime, step_seconds: int = 10) -> None:
        self._base = base
        self._step = step_seconds
        self._counter = count()
        self._lock = Lock()

    def __call__(self) -> datetime:
        with self._lock:
            return self._base + timedelta(seconds=self._step * next(self._counter))


@dataclass
class Harness:
    name: str
    unit: Any
    sessions: Any
    refresh: Any
    clock: Any
    engine: Engine | None = None


def build_harness(name: str, clock: Callable[[], datetime]) -> Harness:
    if name == "memoria":
        sessions = InMemorySessionRepository()
        refresh = InMemoryRefreshTokenRepository()

        return Harness(
            name,
            build_session_refresh_unit(sessions, refresh, clock=clock),
            sessions,
            refresh,
            clock,
        )

    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, _) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    PostgresUserRepository(factory).save(
        User(
            user_id=USER_ID,
            email="a@sura.local",
            password_hash="hash",
            status=UserStatus.ACTIVE,
            roles=("admin",),
        )
    )
    sessions = PostgresSessionRepository(factory)
    refresh = PostgresRefreshTokenRepository(factory)

    return Harness(
        name,
        build_session_refresh_unit(sessions, refresh, clock=clock),
        sessions,
        refresh,
        clock,
        engine,
    )


@pytest.fixture(params=["memoria", "postgres"])
def harness(request) -> Harness:
    return build_harness(request.param, MutableClock(T0))


def semear(
    h: Harness,
    *,
    last_activity_at: datetime | None = None,
    refresh_ttl_seconds: int = 604800,
) -> None:
    h.sessions.save(Session.create(session_id="s0", user_id=USER_ID, started_at=T0))
    h.refresh.save(
        RefreshToken.create(
            refresh_token_id="r0",
            user_id=USER_ID,
            session_id="s0",
            token_hash="h0",
            issued_at=T0,
            refresh_token_ttl_seconds=refresh_ttl_seconds,
        )
    )

    if last_activity_at is not None:
        h.sessions.update_last_activity("s0", last_activity_at)


def pedido(
    sufixo: str = "",
    *,
    token_hash: str = "h0",
    session_id: str = "s0",
    device_id: str | None = None,
    chamadas: list[tuple[RefreshTarget, datetime]] | None = None,
    falhar: bool = False,
) -> SessionRefreshRequest:
    """Monta um pedido cuja fabrica produz material com os instantes recebidos.

    A fabrica registra cada chamada em `chamadas`, para provar que so o vencedor a
    aciona e com `decision_now` (e nao com o instante em que o pedido foi montado).
    """

    def fabrica(target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
        if chamadas is not None:
            chamadas.append((target, decision_now))

        if falhar:
            raise RuntimeError("falha injetada na fabrica")

        sucessora = target.session_id != session_id
        refresh_id = f"r1b{sufixo}" if sucessora else f"r1{sufixo}"
        refresh_hash = f"h1b{sufixo}" if sucessora else f"h1{sufixo}"

        return RefreshArtifacts(
            access_token=f"access-{target.session_id}-{int(decision_now.timestamp())}",
            refresh_token=f"raw-{refresh_id}",
            replacement=RefreshToken.create(
                refresh_token_id=refresh_id,
                user_id=target.user_id,
                session_id=target.session_id,
                token_hash=refresh_hash,
                issued_at=decision_now,
                device_id=target.device_id,
            ),
        )

    return SessionRefreshRequest(
        token_hash=token_hash,
        session_id=session_id,
        user_id=USER_ID,
        device_id=device_id,
        successor_session_id=f"s1{sufixo}",
        artifacts_factory=fabrica,
    )


def estado(h: Harness, sufixo: str = "") -> dict[str, Any]:
    s0 = h.sessions.get_by_id("s0")
    r0 = h.refresh.find_by_hash("h0")

    return {
        "s0": (s0.status, s0.last_activity_at, s0.updated_at, s0.ended_at, s0.end_reason),
        "r0": (r0.status, r0.replaced_by_token_id, r0.revoked_at),
        "s1": h.sessions.get_by_id(f"s1{sufixo}") is not None,
        "r1": h.refresh.find_by_hash(f"h1{sufixo}") is not None,
        "r1b": h.refresh.find_by_hash(f"h1b{sufixo}") is not None,
    }


# --------------------------------------------------------------------------------------
# Decisao entre manter S0 e criar S1
# --------------------------------------------------------------------------------------


def test_SessaoAtivaValidaMantemASessaoRenovaAtividadeERotaciona(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)

    outcome = harness.unit.refresh(pedido())

    s0 = harness.sessions.get_by_id("s0")
    r0 = harness.refresh.find_by_hash("h0")
    r1 = harness.refresh.find_by_hash("h1")

    assert (outcome.kind, outcome.session.session_id, outcome.session_expired_now) == ("same_session", "s0", False)
    assert outcome.decision_now == T0 + timedelta(seconds=600)
    # A inatividade e renovada; o teto nao se move.
    assert s0.status == SessionStatus.ACTIVE
    assert s0.last_activity_at == T0 + timedelta(seconds=600)
    assert (s0.started_at, s0.expires_at) == (T0, T0 + timedelta(seconds=43200))
    # Replacement ligado por `replaced_by_token_id` (FK auto-referente ativa no SQLite).
    assert (r0.status, r0.replaced_by_token_id) == (RefreshTokenStatus.ROTATED, "r1")
    assert (r1.status, r1.session_id) == (RefreshTokenStatus.ACTIVE, "s0")
    # O candidato do outro ramo nunca e persistido.
    assert harness.sessions.get_by_id("s1") is None
    assert harness.refresh.find_by_hash("h1b") is None


@pytest.mark.parametrize(
    ("AtividadeEm", "DecisaoEm", "Esperado"),
    [
        pytest.param(None, 1799, "same_session", id="1799-inatividade"),
        pytest.param(None, 1800, "new_session", id="1800-inatividade"),
        pytest.param(43189, 43199, "same_session", id="43199-teto"),
        pytest.param(43190, 43200, "new_session", id="43200-teto"),
    ],
)
def test_BordasDecidemPelaLeituraSobLock(
    harness: Harness,
    AtividadeEm: int | None,
    DecisaoEm: int,
    Esperado: str,
) -> None:
    ultima_atividade = None if AtividadeEm is None else T0 + timedelta(seconds=AtividadeEm)
    semear(harness, last_activity_at=ultima_atividade)
    harness.clock.current = T0 + timedelta(seconds=DecisaoEm)

    assert harness.unit.refresh(pedido()).kind == Esperado


def test_SessaoVencidaCriaSessaoSucessoraNoInstanteDaDecisao(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=1800)

    outcome = harness.unit.refresh(pedido())

    s0 = harness.sessions.get_by_id("s0")
    s1 = harness.sessions.get_by_id("s1")
    r0 = harness.refresh.find_by_hash("h0")
    r1b = harness.refresh.find_by_hash("h1b")

    assert (outcome.kind, outcome.session.session_id, outcome.session_expired_now) == ("new_session", "s1", True)
    assert (s0.status, s0.end_reason) == (SessionStatus.EXPIRED, "expired")
    # S1 nasce no instante da DECISAO, com atividade e teto proprios.
    assert s1.status == SessionStatus.ACTIVE
    assert (s1.started_at, s1.last_activity_at) == (outcome.decision_now, outcome.decision_now)
    assert s1.expires_at == outcome.decision_now + timedelta(seconds=43200)
    assert (r0.status, r0.replaced_by_token_id) == (RefreshTokenStatus.ROTATED, "r1b")
    assert (r1b.status, r1b.session_id) == (RefreshTokenStatus.ACTIVE, "s1")
    assert harness.refresh.find_by_hash("h1") is None


def test_SessaoJaExpiradaNaoReemiteTransicao(harness: Harness) -> None:
    semear(harness)
    harness.sessions.mark_expired_if_due("s0", T0 + timedelta(seconds=1800))
    harness.clock.current = T0 + timedelta(seconds=1900)

    outcome = harness.unit.refresh(pedido())

    # S0 ja estava EXPIRED: esta transacao cria S1, mas nao efetivou a transicao.
    assert (outcome.kind, outcome.session_expired_now) == ("new_session", False)


@pytest.mark.parametrize(
    "Encerrar",
    [
        pytest.param(lambda sessions: sessions.revoke("s0", "admin"), id="revogada"),
        pytest.param(lambda sessions: sessions.mark_compromised("s0", "reuse"), id="comprometida"),
        pytest.param(lambda sessions: sessions.mark_logged_out("s0", "logout"), id="logout"),
    ],
)
def test_SessaoEncerradaPorDecisaoNuncaRessuscitaMesmoVencidaPorTempo(harness: Harness, Encerrar) -> None:
    semear(harness)
    Encerrar(harness.sessions)
    antes = estado(harness)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    # Muito alem das duas janelas: o tempo nao pode reclassificar o status.
    harness.clock.current = T0 + timedelta(days=2)

    outcome = harness.unit.refresh(pedido(chamadas=chamadas))

    assert outcome.kind == "denied"
    assert outcome.session.status != SessionStatus.ACTIVE
    assert estado(harness) == antes
    assert chamadas == []


def test_SessaoInexistenteEDenied(harness: Harness) -> None:
    outcome = harness.unit.refresh(pedido())

    assert (outcome.kind, outcome.session) == ("denied", None)


# --------------------------------------------------------------------------------------
# Material da resposta: produzido dentro da unidade, com decision_now
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("DecisaoEm", "SessaoAlvo", "HashDoReplacement"),
    [pytest.param(1500, "s0", "h1", id="S0"), pytest.param(2400, "s1", "h1b", id="S1")],
)
def test_FabricaRecebeASessaoEscolhidaEODecisionNow(
    harness: Harness,
    DecisaoEm: int,
    SessaoAlvo: str,
    HashDoReplacement: str,
) -> None:
    # O pedido e montado em T0+600, mas a unidade so decide depois (esperou lock).
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    request = pedido(chamadas=chamadas)
    decisao = T0 + timedelta(seconds=DecisaoEm)
    harness.clock.current = decisao

    outcome = harness.unit.refresh(request)

    replacement = harness.refresh.find_by_hash(HashDoReplacement)

    assert chamadas == [(RefreshTarget(SessaoAlvo, USER_ID, None), decisao)]
    # TTL completo a partir de decision_now, e nao do instante em que o pedido foi montado.
    assert (replacement.issued_at, replacement.expires_at) == (decisao, decisao + timedelta(seconds=604800))
    assert outcome.artifacts.access_token == f"access-{SessaoAlvo}-{int(decisao.timestamp())}"


def _instante_antigo(artifacts: RefreshArtifacts, target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
    del artifacts

    return pedido().artifacts_factory(target, decision_now - timedelta(seconds=300))


def _outra_sessao(artifacts: RefreshArtifacts, target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
    del target, decision_now
    artifacts.replacement.session_id = "sessao-outra"

    return artifacts


@pytest.mark.parametrize("Segundos", [pytest.param(600, id="S0"), pytest.param(1800, id="S1")])
@pytest.mark.parametrize(
    ("Corromper", "Mensagem"),
    [
        pytest.param(_instante_antigo, "instante da decisao", id="issued_at-antigo"),
        pytest.param(_outra_sessao, "nao corresponde", id="session_id-de-outra-sessao"),
    ],
)
def test_MaterialIncoerenteComADecisaoEhRejeitadoComRollback(
    harness: Harness,
    Segundos: int,
    Corromper,
    Mensagem: str,
) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=Segundos)
    antes = estado(harness)
    request = pedido()
    original = request.artifacts_factory
    request = replace(
        request,
        artifacts_factory=lambda target, decision_now: Corromper(original(target, decision_now), target, decision_now),
    )

    with pytest.raises(ValueError, match=Mensagem):
        harness.unit.refresh(request)

    assert estado(harness) == antes


@pytest.mark.parametrize("Segundos", [pytest.param(600, id="S0"), pytest.param(1800, id="S1")])
def test_FalhaNaFabricaDesfazTudoEARepeticaoFunciona(harness: Harness, Segundos: int) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=Segundos)
    antes = estado(harness)

    with pytest.raises(RuntimeError, match="falha injetada na fabrica"):
        harness.unit.refresh(pedido(falhar=True))

    # R0 continua ACTIVE, S0 NAO foi expirada por uma tentativa abortada, sem S1 e sem R1.
    assert estado(harness) == antes
    assert (antes["r0"][0], antes["s0"][0]) == (RefreshTokenStatus.ACTIVE, SessionStatus.ACTIVE)
    assert harness.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}


# --------------------------------------------------------------------------------------
# Perdedor nao tem efeito
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("TokenPerdedor", ["rotacionado", "revogado", "expirado", "inexistente"])
def test_RefreshQuePerdeARotacaoNaoRenovaAtividadeNemExpiraNemCriaSessao(
    harness: Harness,
    TokenPerdedor: str,
) -> None:
    semear(harness, refresh_ttl_seconds=100 if TokenPerdedor == "expirado" else 604800)

    if TokenPerdedor == "rotacionado":
        assert harness.unit.refresh(pedido("-vencedor")).kind == "same_session"
    elif TokenPerdedor == "revogado":
        harness.refresh.mark_revoked("r0", T0, "logout")

    # S0 vencida por tempo: um perdedor NAO pode persistir nem a expiracao, e S0 segue
    # ACTIVE no banco.
    harness.clock.current = T0 + timedelta(seconds=1800 if TokenPerdedor != "expirado" else 100)
    antes = estado(harness, "-perdedor")
    chamadas: list[tuple[RefreshTarget, datetime]] = []

    outcome = harness.unit.refresh(
        pedido(
            "-perdedor",
            token_hash="h-inexistente" if TokenPerdedor == "inexistente" else "h0",
            chamadas=chamadas,
        )
    )

    assert (outcome.kind, outcome.session_expired_now) == ("conflict", False)
    assert estado(harness, "-perdedor") == antes
    assert chamadas == []


@pytest.mark.parametrize("Backend", ["memoria", "postgres"])
def test_VariasRenovacoesSobreOMesmoTokenTemExatamenteUmaVencedora(Backend: str) -> None:
    # Cada leitura do relogio devolve um instante distinto: dá para saber quem escreveu.
    h = build_harness(Backend, StepClock(T0 + timedelta(seconds=600)))
    semear(h)
    quantidade = 6
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    requests = [pedido(f"-{indice}", chamadas=chamadas) for indice in range(quantidade)]

    if Backend == "memoria":
        partida = Barrier(quantidade)

        def executar(request: SessionRefreshRequest) -> SessionRefreshOutcome:
            partida.wait()
            return h.unit.refresh(request)

        with ThreadPoolExecutor(max_workers=quantidade) as executor:
            outcomes = list(executor.map(executar, requests))
    else:
        # SQLite nao tem lock de linha: a disputa real e provada no gate PostgreSQL 16.
        outcomes = [h.unit.refresh(request) for request in requests]

    vencedoras = [outcome for outcome in outcomes if outcome.kind == "same_session"]
    s0 = h.sessions.get_by_id("s0")
    r0 = h.refresh.find_by_hash("h0")

    assert len(vencedoras) == 1
    assert [outcome.kind for outcome in outcomes].count("conflict") == quantidade - 1
    # Exatamente um replacement persistido, o da vencedora, e so ela gerou material.
    assert len(chamadas) == 1
    assert [i for i in range(quantidade) if h.refresh.find_by_hash(f"h1-{i}") is not None] == [
        int(vencedoras[0].replacement.refresh_token_id.removeprefix("r1-"))
    ]
    assert r0.replaced_by_token_id == vencedoras[0].replacement.refresh_token_id
    # A atividade e a da vencedora; perder a corrida nao e reuse nem compromete a sessao.
    assert s0.last_activity_at == vencedoras[0].decision_now
    assert (r0.status, s0.status) == (RefreshTokenStatus.ROTATED, SessionStatus.ACTIVE)


# --------------------------------------------------------------------------------------
# Rollback atomico
# --------------------------------------------------------------------------------------

PADROES_SQL = {
    "successor_session_insert": r"^insert into sessions",
    "replacement_insert": r"^insert into refresh_tokens",
    "rotation_update": r"^update refresh_tokens set status",
    "link_update": r"^update refresh_tokens set replaced_by_token_id",
    "activity_update": r"^update sessions set last_activity_at",
    "expire_update": r"^update sessions set status",
}
PONTOS_POR_RAMO = [
    *[pytest.param(600, ponto, id=f"S0-{ponto}") for ponto in
      ("rotation_update", "replacement_insert", "link_update", "activity_update")],
    *[pytest.param(1800, ponto, id=f"S1-{ponto}") for ponto in
      ("expire_update", "successor_session_insert", "rotation_update", "replacement_insert", "link_update")],
]


@contextmanager
def falha_injetada(h: Harness, ponto: str) -> Iterator[None]:
    padrao = re.compile(PADROES_SQL[ponto], re.IGNORECASE)

    def handler(conn, cursor, statement, parameters, context, executemany):
        del conn, cursor, parameters, context, executemany

        if padrao.match(statement.strip()):
            raise RuntimeError(f"falha injetada em {ponto}")

    event.listen(h.engine, "before_cursor_execute", handler)

    try:
        yield
    finally:
        event.remove(h.engine, "before_cursor_execute", handler)


@pytest.mark.parametrize(("Segundos", "Ponto"), PONTOS_POR_RAMO)
def test_PostgresFalhaAntesDoCommitDesfazTudoEOEstadoEquivaleAoAnterior(Segundos: int, Ponto: str) -> None:
    h = build_harness("postgres", MutableClock(T0 + timedelta(seconds=Segundos)))
    semear(h)
    antes = estado(h)

    with falha_injetada(h, Ponto), pytest.raises(Exception, match="falha injetada"):
        h.unit.refresh(pedido())

    # Rollback total: nenhuma rotacao, atividade, expiracao, sessao ou token novo.
    assert estado(h) == antes
    assert antes["r0"][:2] == (RefreshTokenStatus.ACTIVE, None)
    # A unidade segue utilizavel depois da falha (lock/transacao liberados).
    assert h.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}


@pytest.mark.parametrize("Segundos", [pytest.param(600, id="S0"), pytest.param(1800, id="S1")])
def test_PostgresFalhaNoBeforeCommitDesfazTudo(Segundos: int) -> None:
    h = build_harness("postgres", MutableClock(T0 + timedelta(seconds=Segundos)))
    semear(h)
    antes = estado(h)

    def falhar(_session) -> None:
        raise RuntimeError("falha injetada no before_commit")

    event.listen(h.sessions.session_factory, "before_commit", falhar)

    try:
        with pytest.raises(RuntimeError, match="falha injetada no before_commit"):
            h.unit.refresh(pedido())
    finally:
        event.remove(h.sessions.session_factory, "before_commit", falhar)

    assert estado(h) == antes
    assert h.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}


# --------------------------------------------------------------------------------------
# Montagem e configuracao
# --------------------------------------------------------------------------------------


def test_MemoriaCompartilhaUmUnicoLockEntreSessaoRefreshEUnidade() -> None:
    sessions = InMemorySessionRepository()
    refresh = InMemoryRefreshTokenRepository()
    unit = build_session_refresh_unit(sessions, refresh)

    assert refresh.lock is sessions.lock
    assert unit._lock is sessions.lock
    # Idempotente: montar de novo nao troca o lock.
    build_session_refresh_unit(sessions, refresh)

    assert refresh.lock is sessions.lock


def _fabrica_sqlite():
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    return create_session_factory(engine)


@pytest.mark.parametrize(
    ("Montar", "Mensagem"),
    [
        pytest.param(
            lambda: (InMemorySessionRepository(), PostgresRefreshTokenRepository(_fabrica_sqlite())),
            "mesmo backend",
            id="sessao-memoria-refresh-postgres",
        ),
        pytest.param(
            lambda: (PostgresSessionRepository(_fabrica_sqlite()), InMemoryRefreshTokenRepository()),
            "mesmo backend",
            id="sessao-postgres-refresh-memoria",
        ),
        pytest.param(
            lambda: (PostgresSessionRepository(_fabrica_sqlite()), PostgresRefreshTokenRepository(_fabrica_sqlite())),
            "mesma fabrica",
            id="postgres-com-fabricas-diferentes",
        ),
    ],
)
def test_ParDeRepositoriosSemTransacaoUnicaEhRejeitado(Montar, Mensagem: str) -> None:
    with pytest.raises(ValueError, match=Mensagem):
        build_session_refresh_unit(*Montar())
