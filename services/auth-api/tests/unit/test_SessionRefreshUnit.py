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
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from itertools import count
from threading import Barrier, Event, Lock, RLock, Thread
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
from auth_api.domain.device import Device
from auth_api.domain.refresh_token import RefreshToken, RefreshTokenStatus
from auth_api.domain.session import Session, SessionStatus
from auth_api.domain.user import User, UserStatus
from auth_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from auth_api.infrastructure.repositories import (
    InMemoryDeviceRepository,
    InMemoryRefreshTokenRepository,
    InMemorySessionRepository,
    PostgresDeviceRepository,
    PostgresRefreshTokenRepository,
    PostgresSessionRepository,
    PostgresUserRepository,
    build_session_refresh_unit,
)

T0 = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)
USER_ID = "user-001"
DEVICE_ID = "device-001"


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
    devices: Any = None


def build_harness(name: str, clock: Callable[[], datetime]) -> Harness:
    if name == "memoria":
        sessions = InMemorySessionRepository()
        refresh = InMemoryRefreshTokenRepository()
        devices = InMemoryDeviceRepository()

        return Harness(
            name,
            build_session_refresh_unit(sessions, refresh, clock=clock, device_repository=devices),
            sessions,
            refresh,
            clock,
            devices=devices,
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
        PostgresDeviceRepository(factory),
    )


@pytest.fixture(params=["memoria", "postgres"])
def harness(request) -> Harness:
    return build_harness(request.param, MutableClock(T0))


def semear(
    h: Harness,
    *,
    last_activity_at: datetime | None = None,
    refresh_ttl_seconds: int = 604800,
    device_id: str | None = None,
) -> None:
    if device_id is not None:
        h.devices.save(
            Device.create(
                device_id=device_id,
                user_id=USER_ID,
                device_identifier="identificador-opaco",
                seen_at=T0,
            )
        )

    h.sessions.save(
        Session.create(session_id="s0", user_id=USER_ID, started_at=T0, device_id=device_id)
    )
    h.refresh.save(
        RefreshToken.create(
            refresh_token_id="r0",
            user_id=USER_ID,
            session_id="s0",
            token_hash="h0",
            issued_at=T0,
            refresh_token_ttl_seconds=refresh_ttl_seconds,
            device_id=device_id,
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
    original = pedido().artifacts_factory
    request = pedido()
    request = SessionRefreshRequest(
        request.token_hash,
        request.session_id,
        request.user_id,
        request.device_id,
        request.successor_session_id,
        lambda target, decision_now: Corromper(original(target, decision_now), target, decision_now),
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
# Dispositivo revalidado sob lock
# --------------------------------------------------------------------------------------


def _revogar_device(h: Harness) -> str:
    device = h.devices.get_by_id(DEVICE_ID)
    device.revoke(at=T0 + timedelta(seconds=10), reason="manual")
    h.devices.save(device)

    return DEVICE_ID


def _device_de_outro_usuario(h: Harness) -> str:
    if h.name == "postgres":
        PostgresUserRepository(h.sessions.session_factory).save(
            User(user_id="user-002", email="b@sura.local", password_hash="hash", status=UserStatus.ACTIVE, roles=())
        )

    h.devices.save(Device.create(device_id="device-de-outro", user_id="user-002", device_identifier="outro", seen_at=T0))

    return "device-de-outro"


@pytest.mark.parametrize(
    ("PrepararDevice", "Motivo"),
    [
        pytest.param(_revogar_device, "device_revoked", id="revogado"),
        pytest.param(lambda h: "device-inexistente", "device_not_found", id="inexistente"),
        pytest.param(_device_de_outro_usuario, "device_user_mismatch", id="de-outro-usuario"),
    ],
)
def test_DispositivoInvalidoNegaSemEfeitoENaoChamaAFabrica(harness: Harness, PrepararDevice, Motivo: str) -> None:
    semear(harness, device_id=DEVICE_ID)
    device_id = PrepararDevice(harness)
    antes = estado(harness)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    # S0 vencida: sem a negacao, este refresh criaria S1.
    harness.clock.current = T0 + timedelta(seconds=1800)

    outcome = harness.unit.refresh(pedido(device_id=device_id, chamadas=chamadas))

    assert (outcome.kind, outcome.denial_reason) == ("denied", Motivo)
    assert estado(harness) == antes
    assert chamadas == []


def test_DispositivoAtivoPermiteORefresh(harness: Harness) -> None:
    semear(harness, device_id=DEVICE_ID)
    harness.clock.current = T0 + timedelta(seconds=600)

    assert harness.unit.refresh(pedido(device_id=DEVICE_ID)).kind == "same_session"
    assert harness.refresh.find_by_hash("h1").device_id == DEVICE_ID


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
# Ponto de linearizacao: decision_now e lido DEPOIS dos locks
# --------------------------------------------------------------------------------------


class ObservableLock:
    """RLock que avisa quando OUTRA thread chega a ele e vai esperar.

    Rastreia a profundidade da posse, porque o lock e reentrante: so a liberacao mais
    externa o torna livre.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._owner: int | None = None
        self._depth = 0
        self.waiting = Event()

    def acquire(self, *args, **kwargs) -> bool:
        import threading

        if self._owner is not None and self._owner != threading.get_ident():
            self.waiting.set()

        acquired = self._lock.acquire(*args, **kwargs)

        if acquired:
            self._owner = threading.get_ident()
            self._depth += 1

        return acquired

    def release(self) -> None:
        self._depth -= 1

        if self._depth == 0:
            self._owner = None

        self._lock.release()

    def __enter__(self) -> bool:
        return self.acquire()

    def __exit__(self, *exc: object) -> None:
        self.release()


def _refresh_enquanto_device_esta_bloqueado(
    *,
    inicio: int,
    avancar_para: int,
    chamadas: list,
    refresh_ttl_seconds: int = 604800,
    last_activity_at: datetime | None = None,
) -> tuple[Harness, dict[str, Any], SessionRefreshOutcome]:
    """Memoria: a unidade, ja com o lock compartilhado, espera o lock do dispositivo.

    O ultimo lock da unidade e o do dispositivo; o relogio so avanca enquanto ela espera.
    """

    clock = MutableClock(T0 + timedelta(seconds=inicio))
    h = build_harness("memoria", clock)
    semear(h, device_id=DEVICE_ID, refresh_ttl_seconds=refresh_ttl_seconds, last_activity_at=last_activity_at)
    antes = estado(h)
    observable = ObservableLock()
    h.devices._lock = observable
    resultado: list[SessionRefreshOutcome] = []
    request = pedido(device_id=DEVICE_ID, chamadas=chamadas)

    with observable:
        worker = Thread(target=lambda: resultado.append(h.unit.refresh(request)))
        worker.start()
        assert observable.waiting.wait(timeout=10), "a unidade nao chegou a esperar o device"
        clock.current = T0 + timedelta(seconds=avancar_para)

    worker.join(timeout=10)

    assert not worker.is_alive()

    return h, antes, resultado[0]


def test_MemoriaEsperaPeloDeviceAtravessandoOTetoDecideS1() -> None:
    chamadas: list = []

    h, _, outcome = _refresh_enquanto_device_esta_bloqueado(
        inicio=43199,
        avancar_para=43200,
        chamadas=chamadas,
        last_activity_at=T0 + timedelta(seconds=43189),
    )

    # A decisao usa o instante POSTERIOR a espera: S0 nao e renovada com 43199.
    assert (outcome.kind, outcome.decision_now) == ("new_session", T0 + timedelta(seconds=43200))
    assert h.sessions.get_by_id("s0").status == SessionStatus.EXPIRED
    assert chamadas == [(RefreshTarget("s1", USER_ID, DEVICE_ID), T0 + timedelta(seconds=43200))]


def test_MemoriaEsperaPeloDeviceAtravessandoOExpiresAtDoR0FalhaSemConsumirNada() -> None:
    chamadas: list = []

    h, antes, outcome = _refresh_enquanto_device_esta_bloqueado(
        inicio=50,
        avancar_para=100,
        chamadas=chamadas,
        refresh_ttl_seconds=100,
    )

    # R0 nao consumido, sem atividade, sem S1, sem replacement, sem material.
    assert (outcome.kind, outcome.decision_now) == ("conflict", T0 + timedelta(seconds=100))
    assert estado(h) == antes
    assert chamadas == []


def test_PostgresTravaDispositivoESessaoNessaOrdemAntesDeLerOInstante() -> None:
    clock = MutableClock(T0 + timedelta(seconds=600))
    h = build_harness("postgres", clock)
    semear(h, device_id=DEVICE_ID)
    ordem: list[str] = []
    leituras_do_relogio: list[int] = []
    relogio_original = clock.__class__.__call__

    def observar(conn, cursor, statement, parameters, context, executemany):
        del conn, cursor, parameters, context, executemany
        texto = statement.lstrip().upper()

        if texto.startswith("SELECT") and "FROM DEVICES" in texto:
            ordem.append("devices")
        elif texto.startswith("SELECT") and "FROM SESSIONS" in texto:
            ordem.append("sessions")
        elif texto.startswith("UPDATE REFRESH_TOKENS"):
            ordem.append("refresh_tokens")

    def clock_observavel(self: MutableClock) -> datetime:
        leituras_do_relogio.append(len(ordem))

        return self.current

    clock.__class__.__call__ = clock_observavel
    event.listen(h.engine, "before_cursor_execute", observar)

    try:
        outcome = h.unit.refresh(pedido(device_id=DEVICE_ID))
    finally:
        event.remove(h.engine, "before_cursor_execute", observar)
        clock.__class__.__call__ = relogio_original

    assert outcome.kind == "same_session"
    # Ordem de locks: dispositivo -> sessao -> refresh token.
    assert ordem[:3] == ["devices", "sessions", "refresh_tokens"]
    # O relogio so e lido DEPOIS dos locks de dispositivo e de sessao.
    assert leituras_do_relogio == [2]


def test_TransacaoEmS0AntesDoTetoVenceEUmaOperacaoPosteriorExpiraNormalmente(harness: Harness) -> None:
    semear(harness, last_activity_at=T0 + timedelta(seconds=43189))
    harness.clock.current = T0 + timedelta(seconds=43199)

    assert harness.unit.refresh(pedido()).kind == "same_session"
    # Depois do commit, o teto chega e uma operacao posterior expira S0 por tempo.
    assert harness.sessions.mark_expired_if_due("s0", T0 + timedelta(seconds=43200)) is True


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
    if h.engine is not None:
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

        return

    # Memoria: a falha acontece DEPOIS da mutacao real, para exercitar o rollback local.
    alvo, nome, depois_de_mutar = {
        "successor_session_insert": (h.sessions, "save", False),
        "rotation_update": (h.refresh, "rotate_active_by_hash", True),
        "replacement_insert": (h.refresh, "rotate_active_by_hash", True),
        "link_update": (h.refresh, "rotate_active_by_hash", True),
        "activity_update": (h.sessions, "update_last_activity", True),
        "expire_update": (h.sessions, "mark_expired_if_due", True),
    }[ponto]
    original = getattr(alvo, nome)

    def falhar(*args, **kwargs):
        if depois_de_mutar:
            original(*args, **kwargs)

        raise RuntimeError(f"falha injetada em {ponto}")

    setattr(alvo, nome, falhar)

    try:
        yield
    finally:
        setattr(alvo, nome, original)


@pytest.mark.parametrize(("Segundos", "Ponto"), PONTOS_POR_RAMO)
def test_FalhaAntesDoCommitDesfazTudoEOEstadoEquivaleAoAnterior(harness: Harness, Segundos: int, Ponto: str) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=Segundos)
    antes = estado(harness)

    with falha_injetada(harness, Ponto), pytest.raises(Exception, match="falha injetada"):
        harness.unit.refresh(pedido())

    # Rollback total: nenhuma rotacao, atividade, expiracao, sessao ou token novo.
    assert estado(harness) == antes
    assert antes["r0"][:2] == (RefreshTokenStatus.ACTIVE, None)
    # A unidade segue utilizavel depois da falha (lock/transacao liberados).
    assert harness.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}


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
