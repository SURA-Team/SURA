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
# Ramo da sessao atual
# --------------------------------------------------------------------------------------


def test_SessaoAtivaValidaMantemASessaoRenovaAtividadeERotaciona(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)

    outcome = harness.unit.refresh(pedido())

    s0 = harness.sessions.get_by_id("s0")
    r0 = harness.refresh.find_by_hash("h0")
    r1 = harness.refresh.find_by_hash("h1")

    assert outcome.kind == "same_session"
    assert outcome.decision_now == T0 + timedelta(seconds=600)
    assert outcome.session.session_id == "s0"
    assert outcome.replacement.refresh_token_id == "r1"
    assert outcome.session_expired_now is False
    # I4: a inatividade e renovada. I3: o teto nao se move.
    assert s0.status == SessionStatus.ACTIVE
    assert s0.last_activity_at == T0 + timedelta(seconds=600)
    assert s0.started_at == T0
    assert s0.expires_at == T0 + timedelta(seconds=43200)
    assert (r0.status, r0.replaced_by_token_id) == (RefreshTokenStatus.ROTATED, "r1")
    assert (r1.status, r1.session_id) == (RefreshTokenStatus.ACTIVE, "s0")
    # O candidato perdedor nunca e persistido.
    assert harness.sessions.get_by_id("s1") is None
    assert harness.refresh.find_by_hash("h1b") is None


@pytest.mark.parametrize(
    ("Segundos", "EsperaNova"),
    [(1799, False), (1800, True)],
)
def test_BordaDeInatividadeDecidePelaLeituraSobLock(
    harness: Harness,
    Segundos: int,
    EsperaNova: bool,
) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=Segundos)

    outcome = harness.unit.refresh(pedido())

    assert outcome.kind == ("new_session" if EsperaNova else "same_session")


def test_SessaoVencidaCriaSessaoSucessoraNoInstanteDaDecisao(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=1800)

    outcome = harness.unit.refresh(pedido())

    s0 = harness.sessions.get_by_id("s0")
    s1 = harness.sessions.get_by_id("s1")
    r0 = harness.refresh.find_by_hash("h0")
    r1b = harness.refresh.find_by_hash("h1b")

    assert outcome.kind == "new_session"
    assert outcome.session_expired_now is True
    assert outcome.session.session_id == "s1"
    assert outcome.replacement.refresh_token_id == "r1b"
    assert s0.status == SessionStatus.EXPIRED
    assert s0.end_reason == "expired"
    # S1 nasce no instante da DECISAO, com atividade e teto proprios.
    assert s1.status == SessionStatus.ACTIVE
    assert s1.started_at == outcome.decision_now
    assert s1.last_activity_at == outcome.decision_now
    assert s1.expires_at == outcome.decision_now + timedelta(seconds=43200)
    assert (r0.status, r0.replaced_by_token_id) == (RefreshTokenStatus.ROTATED, "r1b")
    assert (r1b.status, r1b.session_id) == (RefreshTokenStatus.ACTIVE, "s1")
    assert harness.refresh.find_by_hash("h1") is None


def test_SessaoJaExpiradaNaoReemiteTransicao(harness: Harness) -> None:
    semear(harness)
    harness.sessions.mark_expired_if_due("s0", T0 + timedelta(seconds=1800))
    harness.clock.current = T0 + timedelta(seconds=1900)

    outcome = harness.unit.refresh(pedido())

    assert outcome.kind == "new_session"
    # S0 ja estava EXPIRED antes: esta transacao nao efetivou a transicao.
    assert outcome.session_expired_now is False


@pytest.mark.parametrize(
    ("SegundosDesdeInicio", "EsperaNova"),
    [(43199, False), (43200, True)],
)
def test_TetoAbsolutoNaoEDeslocadoPorAtividadeRecente(
    harness: Harness,
    SegundosDesdeInicio: int,
    EsperaNova: bool,
) -> None:
    semear(harness, last_activity_at=T0 + timedelta(seconds=SegundosDesdeInicio - 10))
    harness.clock.current = T0 + timedelta(seconds=SegundosDesdeInicio)

    outcome = harness.unit.refresh(pedido())

    assert outcome.kind == ("new_session" if EsperaNova else "same_session")


@pytest.mark.parametrize(
    "Encerrar",
    [
        lambda sessions: sessions.revoke("s0", "admin"),
        lambda sessions: sessions.mark_compromised("s0", "reuse"),
        lambda sessions: sessions.mark_logged_out("s0", "logout"),
    ],
)
def test_SessaoEncerradaPorDecisaoNuncaRessuscitaMesmoVencidaPorTempo(
    harness: Harness,
    Encerrar,
) -> None:
    semear(harness)
    Encerrar(harness.sessions)
    antes = estado(harness)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    # Muito alem das duas janelas: o tempo nao pode reclassificar o status.
    harness.clock.current = T0 + timedelta(days=2)

    outcome = harness.unit.refresh(pedido(chamadas=chamadas))

    assert outcome.kind == "denied"
    assert outcome.session.status != SessionStatus.ACTIVE
    # Nenhuma rotacao, nenhuma atividade, nenhuma sessao nova, nenhum material gerado.
    assert estado(harness) == antes
    assert chamadas == []


def test_SessaoInexistenteEDenied(harness: Harness) -> None:
    harness.clock.current = T0

    outcome = harness.unit.refresh(pedido())

    assert outcome.kind == "denied"
    assert outcome.session is None


# --------------------------------------------------------------------------------------
# Material da resposta: produzido dentro da unidade, com decision_now
# --------------------------------------------------------------------------------------


def test_FabricaRecebeDecisionNowELeituraPosteriorAoPreparoDoPedido(harness: Harness) -> None:
    # O pedido e montado quando o relogio vale T0+600, mas a unidade so decide em
    # T0+1500 (ficou bloqueada esperando lock). O material deve usar T0+1500.
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)
    request = pedido()
    harness.clock.current = T0 + timedelta(seconds=1500)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    request = pedido(chamadas=chamadas)

    outcome = harness.unit.refresh(request)

    assert outcome.kind == "same_session"
    assert chamadas == [(RefreshTarget("s0", USER_ID, None), T0 + timedelta(seconds=1500))]
    replacement = harness.refresh.find_by_hash("h1")
    # TTL completo a partir de decision_now, e nao do instante em que o pedido foi montado.
    assert replacement.issued_at == T0 + timedelta(seconds=1500)
    assert replacement.expires_at == T0 + timedelta(seconds=1500 + 604800)
    assert outcome.artifacts.access_token == f"access-s0-{int((T0 + timedelta(seconds=1500)).timestamp())}"


def test_FabricaDoRamoSucessorRecebeASessaoNovaEODecisionNow(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=2400)
    chamadas: list[tuple[RefreshTarget, datetime]] = []

    outcome = harness.unit.refresh(pedido(chamadas=chamadas))

    assert outcome.kind == "new_session"
    assert chamadas == [(RefreshTarget("s1", USER_ID, None), T0 + timedelta(seconds=2400))]
    replacement = harness.refresh.find_by_hash("h1b")
    assert replacement.issued_at == T0 + timedelta(seconds=2400)
    assert replacement.expires_at == T0 + timedelta(seconds=2400 + 604800)
    assert harness.sessions.get_by_id("s1").started_at == T0 + timedelta(seconds=2400)


def test_MaterialComInstanteDiferenteDoDaDecisaoEhRejeitadoComRollback(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)
    antes = estado(harness)
    request = pedido()
    original = request.artifacts_factory

    def fabrica_com_instante_antigo(target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
        return original(target, decision_now - timedelta(seconds=300))

    request = SessionRefreshRequest(
        request.token_hash,
        request.session_id,
        request.user_id,
        request.device_id,
        request.successor_session_id,
        fabrica_com_instante_antigo,
    )

    with pytest.raises(ValueError, match="instante da decisao"):
        harness.unit.refresh(request)

    assert estado(harness) == antes


@pytest.mark.parametrize("Segundos", [600, 1800])
def test_FalhaNaFabricaDesfazTudoNosDoisRamos(harness: Harness, Segundos: int) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=Segundos)
    antes = estado(harness)

    with pytest.raises(RuntimeError, match="falha injetada na fabrica"):
        harness.unit.refresh(pedido(falhar=True))

    # R0 continua ACTIVE, S0 NAO foi expirada por uma tentativa abortada, sem S1 e sem R1.
    assert estado(harness) == antes
    assert antes["r0"][0] == RefreshTokenStatus.ACTIVE
    assert antes["s0"][0] == SessionStatus.ACTIVE
    # A unidade segue utilizavel e a repeticao funciona.
    assert harness.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}


# --------------------------------------------------------------------------------------
# Usuario e dispositivo revalidados sob lock
# --------------------------------------------------------------------------------------


def test_DispositivoRevogadoNegaSemEfeitoENaoChamaAFabrica(harness: Harness) -> None:
    semear(harness, device_id=DEVICE_ID)
    device = harness.devices.get_by_id(DEVICE_ID)
    device.revoke(at=T0 + timedelta(seconds=10), reason="manual")
    harness.devices.save(device)
    antes = estado(harness)
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    harness.clock.current = T0 + timedelta(seconds=1800)

    outcome = harness.unit.refresh(pedido(device_id=DEVICE_ID, chamadas=chamadas))

    assert outcome.kind == "denied"
    assert outcome.denial_reason == "device_revoked"
    # Sem rotacao, sem atividade, sem expiracao de S0 e sem S1 (mesmo com S0 vencida).
    assert estado(harness) == antes
    assert chamadas == []


def test_DispositivoInexistenteOuDeOutroUsuarioNega(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)

    inexistente = harness.unit.refresh(pedido(device_id="device-inexistente"))

    assert (inexistente.kind, inexistente.denial_reason) == ("denied", "device_not_found")

    if harness.name == "postgres":
        PostgresUserRepository(harness.sessions.session_factory).save(
            User(
                user_id="user-002",
                email="b@sura.local",
                password_hash="hash",
                status=UserStatus.ACTIVE,
                roles=(),
            )
        )

    harness.devices.save(
        Device.create(
            device_id="device-de-outro",
            user_id="user-002",
            device_identifier="outro",
            seen_at=T0,
        )
    )

    outro = harness.unit.refresh(pedido(device_id="device-de-outro"))

    assert (outro.kind, outro.denial_reason) == ("denied", "device_user_mismatch")
    assert harness.refresh.find_by_hash("h0").status == RefreshTokenStatus.ACTIVE


def test_DispositivoAtivoPermiteORefresh(harness: Harness) -> None:
    semear(harness, device_id=DEVICE_ID)
    harness.clock.current = T0 + timedelta(seconds=600)

    outcome = harness.unit.refresh(pedido(device_id=DEVICE_ID))

    assert outcome.kind == "same_session"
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
        # Outro refresh ja venceu R0.
        assert harness.unit.refresh(pedido("-vencedor")).kind == "same_session"
    elif TokenPerdedor == "revogado":
        harness.refresh.mark_revoked("r0", T0, "logout")

    # Sessao vencida por tempo: um perdedor NAO pode persistir nem a expiracao.
    harness.clock.current = T0 + timedelta(seconds=1800 if TokenPerdedor != "expirado" else 100)
    antes = estado(harness, "-perdedor")
    chamadas: list[tuple[RefreshTarget, datetime]] = []
    request = pedido(
        "-perdedor",
        token_hash="h-inexistente" if TokenPerdedor == "inexistente" else "h0",
        chamadas=chamadas,
    )

    outcome = harness.unit.refresh(request)

    assert outcome.kind == "conflict"
    assert outcome.session_expired_now is False
    assert estado(harness, "-perdedor") == antes
    assert harness.sessions.get_by_id("s1-perdedor") is None
    assert harness.refresh.find_by_hash("h1-perdedor") is None
    assert harness.refresh.find_by_hash("h1b-perdedor") is None
    # O perdedor nao gera nenhum token.
    assert chamadas == []


def test_PerdedorSobreSessaoVencidaDeixaAsessaoAtivaSemEfeitoPersistido(harness: Harness) -> None:
    # A expiracao so e efetivada junto com uma rotacao vencedora: um perdedor faz
    # rollback, e a sessao segue ACTIVE no banco (vencida apenas pelo predicado).
    semear(harness)
    harness.refresh.mark_revoked("r0", T0, "logout")
    harness.clock.current = T0 + timedelta(seconds=1800)

    outcome = harness.unit.refresh(pedido())
    s0 = harness.sessions.get_by_id("s0")

    assert outcome.kind == "conflict"
    assert s0.status == SessionStatus.ACTIVE
    assert s0.is_expired(harness.clock.current) is True


def test_VariasPerdedorasSobreOMesmoTokenTemExatamenteUmaVencedora() -> None:
    for nome in ("memoria", "postgres"):
        clock = StepClock(T0 + timedelta(seconds=600))
        h = build_harness(nome, clock)
        semear(h)
        quantidade = 6
        chamadas: list[tuple[RefreshTarget, datetime]] = []
        requests = [pedido(f"-{indice}", chamadas=chamadas) for indice in range(quantidade)]

        if nome == "memoria":
            partida = Barrier(quantidade)

            def executar(request: SessionRefreshRequest, partida: Barrier = partida, h: Harness = h):
                partida.wait()
                return h.unit.refresh(request)

            with ThreadPoolExecutor(max_workers=quantidade) as executor:
                outcomes = list(executor.map(executar, requests))
        else:
            outcomes = [h.unit.refresh(request) for request in requests]

        vencedoras = [outcome for outcome in outcomes if outcome.kind == "same_session"]
        perdedoras = [outcome for outcome in outcomes if outcome.kind == "conflict"]
        persistidos = [
            indice for indice in range(quantidade) if h.refresh.find_by_hash(f"h1-{indice}") is not None
        ]
        s0 = h.sessions.get_by_id("s0")
        r0 = h.refresh.find_by_hash("h0")

        assert len(vencedoras) == 1, nome
        assert len(perdedoras) == quantidade - 1, nome
        # Exatamente um replacement persistido, e e o da vencedora, e so ela gerou material.
        assert len(persistidos) == 1, nome
        assert len(chamadas) == 1, nome
        assert r0.replaced_by_token_id == vencedoras[0].replacement.refresh_token_id, nome
        # A atividade e a da vencedora: nenhuma perdedora (cada uma leu um instante
        # diferente do relogio) escreveu.
        assert s0.last_activity_at == vencedoras[0].decision_now, nome
        assert all(outcome.decision_now != s0.last_activity_at for outcome in perdedoras), nome
        # Perder a corrida nao e reuse nem compromete a sessao.
        assert r0.status == RefreshTokenStatus.ROTATED, nome
        assert s0.status == SessionStatus.ACTIVE, nome


# --------------------------------------------------------------------------------------
# Ponto de linearizacao: decision_now e lido DEPOIS do lock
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


def test_MemoriaDecisionNowELidoDepoisDeAdquirirOLock() -> None:
    # A requisicao entra antes do teto (43199 s) e fica bloqueada ate depois dele.
    clock = MutableClock(T0 + timedelta(seconds=43199))
    h = build_harness("memoria", clock)
    semear(h, last_activity_at=T0 + timedelta(seconds=43189))
    observable = ObservableLock()
    h.sessions._lock = observable
    h.refresh.adopt_lock(observable)
    h.unit._lock = observable
    resultado: list[SessionRefreshOutcome] = []
    request = pedido()

    with observable:
        worker = Thread(target=lambda: resultado.append(h.unit.refresh(request)))
        worker.start()
        assert observable.waiting.wait(timeout=10), "a thread nao chegou a esperar o lock"
        # O lock e liberado quando o relogio ja passou do teto.
        clock.current = T0 + timedelta(seconds=43200)

    worker.join(timeout=10)

    assert not worker.is_alive()
    assert resultado[0].decision_now == T0 + timedelta(seconds=43200)
    # S0 nao pode ser tratada como valida com um snapshot antigo: o sucesso e em S1.
    assert resultado[0].kind == "new_session"
    assert h.sessions.get_by_id("s0").status == SessionStatus.EXPIRED


def test_PostgresDecisionNowELidoDepoisDoSelectQueAdquireOLock() -> None:
    clock = MutableClock(T0 + timedelta(seconds=43199))
    h = build_harness("postgres", clock)
    semear(h, last_activity_at=T0 + timedelta(seconds=43189))

    def depois_do_select_da_sessao(conn, cursor, statement, parameters, context, executemany):
        del conn, cursor, parameters, context, executemany

        if statement.lstrip().upper().startswith("SELECT") and "FROM sessions" in statement:
            # No PostgreSQL, neste ponto o lock da linha ja foi adquirido. O tempo
            # avanca enquanto a transacao ja esta decidindo.
            clock.current = T0 + timedelta(seconds=43200)

    event.listen(h.engine, "after_cursor_execute", depois_do_select_da_sessao)

    try:
        outcome = h.unit.refresh(pedido())
    finally:
        event.remove(h.engine, "after_cursor_execute", depois_do_select_da_sessao)

    assert outcome.decision_now == T0 + timedelta(seconds=43200)
    assert outcome.kind == "new_session"
    assert h.sessions.get_by_id("s0").status == SessionStatus.EXPIRED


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

    outcome = harness.unit.refresh(pedido())

    assert outcome.kind == "same_session"
    assert harness.sessions.get_by_id("s0").status == SessionStatus.ACTIVE
    # Depois do commit, o teto chega e uma operacao posterior expira S0 por tempo.
    assert harness.sessions.mark_expired_if_due("s0", T0 + timedelta(seconds=43200)) is True
    assert harness.sessions.get_by_id("s0").status == SessionStatus.EXPIRED


# --------------------------------------------------------------------------------------
# Rollback atomico
# --------------------------------------------------------------------------------------

PONTOS_SAME = ["rotation_update", "replacement_insert", "link_update", "activity_update"]
PONTOS_ENDED = [
    "expire_update",
    "successor_session_insert",
    "rotation_update",
    "replacement_insert",
    "link_update",
]
PADROES_SQL = {
    "successor_session_insert": r"^insert into sessions",
    "replacement_insert": r"^insert into refresh_tokens",
    "rotation_update": r"^update refresh_tokens set status",
    "link_update": r"^update refresh_tokens set replaced_by_token_id",
    "activity_update": r"^update sessions set last_activity_at",
    "expire_update": r"^update sessions set status",
}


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
    originais: dict[str, Any] = {}

    def depois_de_mutar(objeto: Any, nome: str) -> None:
        original = getattr(objeto, nome)
        originais[nome] = (objeto, original)

        def envolvido(*args, **kwargs):
            original(*args, **kwargs)

            raise RuntimeError(f"falha injetada em {ponto}")

        setattr(objeto, nome, envolvido)

    if ponto == "successor_session_insert":
        original_save = h.sessions.save
        originais["save"] = (h.sessions, original_save)

        def save_que_falha(*args, **kwargs):
            raise RuntimeError(f"falha injetada em {ponto}")

        h.sessions.save = save_que_falha
    elif ponto in {"rotation_update", "replacement_insert", "link_update"}:
        depois_de_mutar(h.refresh, "rotate_active_by_hash")
    elif ponto == "activity_update":
        depois_de_mutar(h.sessions, "update_last_activity")
    elif ponto == "expire_update":
        depois_de_mutar(h.sessions, "mark_expired_if_due")

    try:
        yield
    finally:
        for nome, (objeto, original) in originais.items():
            setattr(objeto, nome, original)


@pytest.mark.parametrize(
    ("Segundos", "Pontos"),
    [(600, PONTOS_SAME), (1800, PONTOS_ENDED)],
)
def test_FalhaAntesDoCommitDesfazTudoEOEstadoEquivaleAoAnterior(
    harness: Harness,
    Segundos: int,
    Pontos: list[str],
) -> None:
    for ponto in Pontos:
        semear(harness) if harness.sessions.get_by_id("s0") is None else None
        harness.clock.current = T0 + timedelta(seconds=Segundos)
        antes = estado(harness)

        with falha_injetada(harness, ponto), pytest.raises(Exception, match="falha injetada"):
            harness.unit.refresh(pedido())

        # Rollback total: nenhuma rotacao, atividade, expiracao, sessao ou token novo.
        assert estado(harness) == antes, (harness.name, ponto)
        assert antes["r0"][0] == RefreshTokenStatus.ACTIVE
        assert antes["r0"][1] is None

    # A unidade segue utilizavel depois de falhas (lock/transacao liberados).
    assert harness.unit.refresh(pedido("-final")).kind in {"same_session", "new_session"}


def test_RefreshQueFalhaNaoRenovaAtividadeEmNenhumaTentativa(harness: Harness) -> None:
    # Cenario reproduzido pela revisao: t=1200 e t=2400, a rotacao falha nas duas.
    semear(harness)
    atividade_inicial = harness.sessions.get_by_id("s0").last_activity_at

    for segundos in (1200, 2400):
        harness.clock.current = T0 + timedelta(seconds=segundos)
        # A sessao viva so existe ate 1800 s: a segunda tentativa cairia no ramo S1,
        # entao reativa-se a atividade apenas para manter o cenario no ramo S0.
        if segundos == 2400:
            harness.sessions.update_last_activity("s0", T0 + timedelta(seconds=2300))
            atividade_inicial = harness.sessions.get_by_id("s0").last_activity_at

        with falha_injetada(harness, "rotation_update"), pytest.raises(Exception, match="falha injetada"):
            harness.unit.refresh(pedido())

        assert harness.sessions.get_by_id("s0").last_activity_at == atividade_inicial
        assert harness.refresh.find_by_hash("h0").status == RefreshTokenStatus.ACTIVE
        assert harness.refresh.find_by_hash("h1") is None
        assert harness.sessions.get_by_id("s1") is None
        assert harness.sessions.get_by_id("s0").status == SessionStatus.ACTIVE


# --------------------------------------------------------------------------------------
# Foreign keys reais e cadeia de reuse
# --------------------------------------------------------------------------------------


def test_PostgresRespeitaAFkAutoReferenteENaoViolaEmNenhumDosRamos() -> None:
    h = build_harness("postgres", MutableClock(T0 + timedelta(seconds=600)))
    semear(h)

    assert h.unit.refresh(pedido()).kind == "same_session"
    # `replaced_by_token_id` aponta para uma linha que existe (FK ativa).
    assert h.refresh.find_by_hash("h0").replaced_by_token_id == "r1"


def test_ContencaoDeReuseAcompanhaACadeiaCriadaPelaUnidade(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=1800)
    primeiro = harness.unit.refresh(pedido("-a"))

    assert primeiro.kind == "new_session"

    # R1b (em s1-a) e o rabo. Uma segunda renovacao, tambem vencida, cria s2.
    harness.clock.current = T0 + timedelta(seconds=1800 + 1800)
    segundo = harness.unit.refresh(pedido("-b", token_hash="h1b-a", session_id="s1-a"))

    assert segundo.kind == "new_session"

    sessoes = harness.refresh.mark_reused_and_revoke_chain("r0", harness.clock.current)

    assert sessoes == ("s0", "s1-a", "s1-b")
    assert harness.refresh.find_by_hash("h1b-b").status == RefreshTokenStatus.REVOKED
    assert harness.refresh.find_by_hash("h1b-a").status == RefreshTokenStatus.ROTATED


def test_ContencaoPrimeiraFazARotacaoPosteriorDoRaboPerder(harness: Harness) -> None:
    semear(harness)
    harness.clock.current = T0 + timedelta(seconds=600)

    assert harness.unit.refresh(pedido()).kind == "same_session"
    harness.refresh.mark_reused_and_revoke_chain("r0", harness.clock.current)
    chamadas: list[tuple[RefreshTarget, datetime]] = []

    # R1 foi revogado pela contencao: uma rotacao que chegue depois perde.
    outcome = harness.unit.refresh(pedido("-tardio", token_hash="h1", chamadas=chamadas))

    assert outcome.kind == "conflict"
    assert harness.refresh.find_by_hash("h1-tardio") is None
    assert harness.sessions.get_by_id("s1-tardio") is None
    assert chamadas == []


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


def test_ParMistoDeRepositoriosEhRejeitado() -> None:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    factory = create_session_factory(engine)

    with pytest.raises(ValueError, match="mesmo backend"):
        build_session_refresh_unit(InMemorySessionRepository(), PostgresRefreshTokenRepository(factory))

    with pytest.raises(ValueError, match="mesmo backend"):
        build_session_refresh_unit(PostgresSessionRepository(factory), InMemoryRefreshTokenRepository())


def test_PostgresExigeAMesmaFabricaDeSessoesNosDoisRepositorios() -> None:
    def nova_fabrica():
        engine = create_database_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        return create_session_factory(engine)

    with pytest.raises(ValueError, match="mesma fabrica"):
        build_session_refresh_unit(
            PostgresSessionRepository(nova_fabrica()),
            PostgresRefreshTokenRepository(nova_fabrica()),
        )


# --------------------------------------------------------------------------------------
# Memoria: decision_now e lido DEPOIS da espera pelo dispositivo
# --------------------------------------------------------------------------------------


def _memoria_com_device_bloqueado(
    *,
    inicio: int,
    refresh_ttl_seconds: int = 604800,
    last_activity_at: datetime | None = None,
) -> tuple[Harness, ObservableLock, MutableClock]:
    clock = MutableClock(T0 + timedelta(seconds=inicio))
    h = build_harness("memoria", clock)
    semear(
        h,
        device_id=DEVICE_ID,
        refresh_ttl_seconds=refresh_ttl_seconds,
        last_activity_at=last_activity_at,
    )
    observable = ObservableLock()
    # O lock proprio do repositorio de dispositivos, que a unidade toma ao reler o device.
    h.devices._lock = observable

    return h, observable, clock


def _refresh_enquanto_device_esta_bloqueado(
    h: Harness,
    observable: ObservableLock,
    clock: MutableClock,
    *,
    avancar_para: int,
    chamadas: list,
) -> SessionRefreshOutcome:
    resultado: list[SessionRefreshOutcome] = []
    request = pedido(device_id=DEVICE_ID, chamadas=chamadas)

    with observable:
        worker = Thread(target=lambda: resultado.append(h.unit.refresh(request)))
        worker.start()
        assert observable.waiting.wait(timeout=10), "a unidade nao chegou a esperar o device"
        # O tempo passa enquanto a unidade espera: o lock so e liberado depois dele.
        clock.current = T0 + timedelta(seconds=avancar_para)

    worker.join(timeout=10)

    assert not worker.is_alive()

    return resultado[0]


def test_MemoriaEsperaPeloDeviceAtravessandoOTetoDecideS1() -> None:
    h, observable, clock = _memoria_com_device_bloqueado(
        inicio=43199,
        last_activity_at=T0 + timedelta(seconds=43189),
    )
    chamadas: list = []

    outcome = _refresh_enquanto_device_esta_bloqueado(
        h, observable, clock, avancar_para=43200, chamadas=chamadas
    )

    assert outcome.decision_now == T0 + timedelta(seconds=43200)
    # A decisao usa o instante POSTERIOR a espera: S0 nao e renovada com 43199.
    assert outcome.kind == "new_session"
    assert h.sessions.get_by_id("s0").status == SessionStatus.EXPIRED
    assert chamadas == [(RefreshTarget("s1", USER_ID, DEVICE_ID), T0 + timedelta(seconds=43200))]


def test_MemoriaEsperaPeloDeviceAtravessandoOExpiresAtDoR0FalhaSemConsumirNada() -> None:
    h, observable, clock = _memoria_com_device_bloqueado(inicio=50, refresh_ttl_seconds=100)
    antes = estado(h)
    chamadas: list = []

    outcome = _refresh_enquanto_device_esta_bloqueado(
        h, observable, clock, avancar_para=100, chamadas=chamadas
    )

    assert outcome.kind == "conflict"
    assert outcome.decision_now == T0 + timedelta(seconds=100)
    # R0 nao consumido, sem atividade, sem S1, sem replacement, sem material.
    assert estado(h) == antes
    assert h.refresh.find_by_hash("h0").status == RefreshTokenStatus.ACTIVE
    assert h.sessions.get_by_id("s1") is None
    assert h.refresh.find_by_hash("h1") is None
    assert chamadas == []


# --------------------------------------------------------------------------------------
# Material produzido pela fabrica incoerente com os vinculos esperados
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("Segundos", [600, 1800])
def test_ReplacementDeOutraSessaoEhRejeitadoComRollback(
    harness: Harness,
    Segundos: int,
) -> None:
    # O material precisa apontar para a sessao que a unidade escolheu (S0 ou S1).
    semear(harness, device_id=DEVICE_ID)
    harness.clock.current = T0 + timedelta(seconds=Segundos)
    antes = estado(harness)
    original = pedido(device_id=DEVICE_ID).artifacts_factory

    def fabrica_incoerente(target: RefreshTarget, decision_now: datetime) -> RefreshArtifacts:
        artifacts = original(target, decision_now)
        artifacts.replacement.session_id = "sessao-outra"

        return artifacts

    request = pedido(device_id=DEVICE_ID)
    request = SessionRefreshRequest(
        request.token_hash,
        request.session_id,
        request.user_id,
        request.device_id,
        request.successor_session_id,
        fabrica_incoerente,
    )

    with pytest.raises(ValueError, match="nao corresponde"):
        harness.unit.refresh(request)

    assert estado(harness) == antes
    assert antes["r0"][0] == RefreshTokenStatus.ACTIVE


def test_PostgresFalhaNoBeforeCommitDesfazTudoNosDoisRamos() -> None:
    for segundos in (600, 1800):
        h = build_harness("postgres", MutableClock(T0 + timedelta(seconds=segundos)))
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

        assert estado(h) == antes, segundos
        assert h.unit.refresh(pedido("-repeticao")).kind in {"same_session", "new_session"}
