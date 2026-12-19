"""O item do historico na transacao da alteracao, num PostgreSQL de verdade (SPEC-012, T016).

Cenarios 1.1, 1.2, 1.4, 1.6 e 1.9 (FR-001 e SC-001): a alteracao e os itens dela gravam
juntos ou nenhum dos dois grava, em todas as operacoes de escrita, e cada item guarda o
valor anterior lido com a linha travada, mesmo com duas gravacoes simultaneas.

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from itertools import count
from pathlib import Path
from threading import Event
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from structure_write_support import (
    ADMIN,
    EFFECT_OPERATIONS,
    NOW,
    OPERATIONS,
    SEEDED_ENTRY_ID,
    StructureServices,
    entry_summary,
    property_data,
    seed_structure,
    stored_entries,
    stored_rows,
)

from org_api.application.errors import (
    JobTitleAlreadyExistsError,
    PreconditionFailedError,
    SectorAlreadyExistsError,
    StructureConfirmationError,
)
from org_api.application.history_recorder import NO_HISTORY, HistoryWriter
from org_api.domain.history import (
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryTarget,
)
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.property import Property, PropertyType
from org_api.domain.property_sector_managers import SectorManager
from org_api.domain.sector import Sector, SectorType
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertySectorManagerRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorJobTitleRepository,
    PostgresSectorRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
WAIT_SECONDS = 20

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


@pytest.fixture
def factory(banco: Engine) -> sessionmaker[Session]:
    session_factory = create_session_factory(banco)
    seed_structure(session_factory)

    return session_factory


def _services(factory: sessionmaker[Session], prefix: str = "item") -> StructureServices:
    numbers = count(1)

    return StructureServices(factory, lambda: f"{prefix}-{next(numbers)}")


# Uma operacao so


@pytest.mark.parametrize("operation", OPERATIONS)
def test_AlteracaoEItensGravamJuntosOuNenhumGrava(
    factory: sessionmaker[Session], operation: str
) -> None:
    run, expected = OPERATIONS[operation]
    before = stored_rows(factory)

    # A insercao do item falha: a alteracao e desfeita, e a violacao nao vira 409 nem 412.
    with pytest.raises(IntegrityError) as failure:
        run(StructureServices(factory, lambda: SEEDED_ENTRY_ID))
    assert failure.value.orig.diag.table_name == "structure_history_entries"  # type: ignore[union-attr]
    assert stored_rows(factory) == before

    # A alteracao falha depois da insercao do item, no commit: o item tambem se desfaz.
    def refuse_commit(session: Session) -> None:
        raise RuntimeError("commit recusado")

    event.listen(factory, "before_commit", refuse_commit)
    # Nas operacoes que cancelam convites, a falha no commit vira a excecao da SPEC-010 (D13).
    with pytest.raises((RuntimeError, StructureConfirmationError)):
        run(_services(factory))
    event.remove(factory, "before_commit", refuse_commit)
    assert stored_rows(factory) == before

    # Sem falha, a alteracao e todos os itens dela ficam gravados, no mesmo instante.
    run(_services(factory))
    after = stored_rows(factory)
    assert [name for name in after if after[name] != before[name]] != ["structure_history_entries"]
    entries = stored_entries(factory)
    assert [entry_summary(entry) for entry in entries] == expected
    assert {(item.actor_id, item.actor_name, item.occurred_at) for item in entries} == {
        ("admin-1", "Nome admin-1", NOW)
    }


# Efeitos automaticos das inativacoes e da exclusao (SPEC-010, FR-025)


@pytest.mark.parametrize("operation", EFFECT_OPERATIONS)
def test_EfeitoGravaItensNaMesmaTransacaoDaOperacao(
    factory: sessionmaker[Session], operation: str
) -> None:
    arrange, run, expected = EFFECT_OPERATIONS[operation]
    arrange(factory)
    before = stored_rows(factory)
    refused = StructureServices(factory, lambda: SEEDED_ENTRY_ID)

    # A insercao do item falha: nada e aplicado e nenhum convite e cancelado.
    with pytest.raises(IntegrityError):
        run(refused)
    assert stored_rows(factory) == before
    assert refused.canceller.requests == []

    run(_services(factory))
    assert [entry_summary(entry) for entry in stored_entries(factory)] == expected


def _entry(*_: object) -> tuple[HistoryEntry, ...]:
    """Um item valido, seja qual for o efeito: a recusa vem da alteracao."""

    return (
        HistoryEntry(
            entry_id="item-da-recusa",
            target=HistoryTarget.SECTOR,
            action=HistoryAction.UPDATED,
            occurred_at=NOW,
            actor=HistoryActor("admin-1", None),
            sector_id="s-1",
        ),
    )


def _refusals() -> dict[str, tuple[type[Exception], Callable[[Any, HistoryWriter], object]]]:
    manager = (SectorManager("u-9", True, 0, NOW, "admin-1"),)
    repeated = JobTitle.new("c-9", "CAR-9", JobTitleData(name="Gerente"), NOW)
    stale = Property("p-1", "PRO-p-1", property_data("X", "11111111000111", "u-1"), NOW, NOW, 7)

    return {
        "propriedade": (
            PreconditionFailedError,
            lambda db, history: PostgresPropertyRepository(db).save(stale, history),
        ),
        "setor": (
            SectorAlreadyExistsError,
            lambda db, history: PostgresSectorRepository(db).save(
                Sector.new("s-9", "Recepcao", SectorType.SUPPORT, NOW, code="SET-9"), history
            ),
        ),
        "cargo": (
            JobTitleAlreadyExistsError,
            lambda db, history: PostgresJobTitleRepository(db).save(repeated, history),
        ),
        "edicao do cargo": (
            JobTitleAlreadyExistsError,
            lambda db, history: PostgresJobTitleRepository(db).update_data(
                "c-2", JobTitleData(name="Gerente"), NOW, history
            ),
        ),
        "setor na propriedade": (
            PreconditionFailedError,
            lambda db, history: PostgresPropertySectorManagerRepository(db).replace(
                "p-1", "s-1", manager, 1, history
            ),
        ),
        "setores do tipo": (
            PreconditionFailedError,
            lambda db, history: PostgresPropertyTypeSectorRepository(db).replace(
                PropertyType.HOTEL, ("s-2",), 1, history
            ),
        ),
        "cargos do setor": (
            PreconditionFailedError,
            lambda db, history: PostgresSectorJobTitleRepository(db).replace(
                "s-1", ("c-2",), 1, history
            ),
        ),
    }


@pytest.mark.parametrize("record", _refusals())
def test_AlteracaoRecusadaPeloBancoNaoDeixaItem(
    factory: sessionmaker[Session], record: str
) -> None:
    # O conflito que chega ao banco, depois das conferencias do servico, continua 409 ou 412.
    error, write = _refusals()[record]
    before = stored_rows(factory)

    with pytest.raises(error):
        write(factory, _entry)

    assert stored_rows(factory) == before


# Duas operacoes simultaneas


def _run_overlapped(
    factory: sessionmaker[Session],
    first: Callable[[StructureServices], object],
    second: Callable[[StructureServices], object],
) -> None:
    """Roda `second` enquanto `first` esta com a transacao aberta, e espera os dois.

    O identificador do item e pedido dentro da transacao, com as linhas travadas: `first`
    so recebe o dele depois que `second` fica parado numa trava do banco.
    """

    holding, release = Event(), Event()
    numbers = count(1)

    def held_id() -> str:
        holding.set()
        assert release.wait(WAIT_SECONDS)
        return f"primeiro-{next(numbers)}"

    with ThreadPoolExecutor(2) as pool:
        running = pool.submit(first, StructureServices(factory, held_id))
        try:
            assert holding.wait(WAIT_SECONDS)
            waiting = pool.submit(second, _services(factory, "segundo"))
            _wait_for_lock(factory, waiting.done)
        finally:
            release.set()
        running.result(WAIT_SECONDS)
        waiting.result(WAIT_SECONDS)


def _wait_for_lock(factory: sessionmaker[Session], finished: Callable[[], bool]) -> None:
    waiting = text(
        "SELECT count(*) FROM pg_stat_activity"
        " WHERE datname = current_database() AND wait_event_type = 'Lock'"
    )
    deadline = time.monotonic() + WAIT_SECONDS
    while time.monotonic() < deadline:
        assert not finished(), "a segunda gravacao passou sem esperar a primeira"
        with factory() as session:
            if session.scalar(waiting):
                return
        time.sleep(0.05)
    raise AssertionError("a segunda gravacao nao chegou a trava")


def _values(factory: sessionmaker[Session], record: str) -> list[tuple[str, Any, Any]]:
    """Campo, valor anterior e valor novo de cada item do registro, na ordem da gravacao."""

    return [
        (change["field"], change["previousValue"], change["newValue"])
        for entry in stored_entries(factory)
        if entry_summary(entry)[0] == record
        for change in entry.changes
    ]


def test_EdicoesSimultaneasDoCargoGuardamOValorAnteriorCerto(
    factory: sessionmaker[Session],
) -> None:
    def rename(name: str) -> Callable[[StructureServices], object]:
        return lambda st: st.job_titles.update(ADMIN, "c-2", JobTitleData(name=name))

    _run_overlapped(factory, rename("Atendente"), rename("Mensageiro"))

    assert _values(factory, "c-2") == [
        ("name", "Recepcionista", "Atendente"),
        ("name", "Atendente", "Mensageiro"),
    ]


def test_EdicaoDoCargoNaoDesfazOSuperiorGravadoAoMesmoTempo(
    factory: sessionmaker[Session],
) -> None:
    _run_overlapped(
        factory,
        lambda st: st.job_titles.update_parent(ADMIN, "c-2", "c-1"),
        lambda st: st.job_titles.update(ADMIN, "c-2", JobTitleData(name="Atendente")),
    )

    stored = PostgresJobTitleRepository(factory).get_by_id("c-2")
    assert stored is not None
    assert (stored.name, stored.parent_job_title_id) == ("Atendente", "c-1")
    assert len(_values(factory, "c-2")) == 2


def test_DoisTiposComOMesmoSetorGuardamAListaAnteriorCerta(
    factory: sessionmaker[Session],
) -> None:
    _run_overlapped(
        factory,
        lambda st: st.types.replace(ADMIN, PropertyType.HOTEL, ["s-1", "s-2"], 2),
        lambda st: st.types.replace(ADMIN, PropertyType.HEADQUARTERS, ["s-2"], 1),
    )

    first, second = _values(factory, "s-2")
    assert first == ("propertyTypes", [], ["hotel"])
    assert second[1] == ["hotel"]
    assert sorted(second[2]) == ["headquarters", "hotel"]


def test_DoisSetoresComOMesmoCargoGuardamAListaAnteriorCerta(
    factory: sessionmaker[Session],
) -> None:
    _run_overlapped(
        factory,
        lambda st: st.sector_job_titles.replace(ADMIN, "s-1", ["c-1", "c-2"], 2),
        lambda st: st.sector_job_titles.replace(ADMIN, "s-2", ["c-2"], 1),
    )

    first, second = _values(factory, "c-2")
    assert first == ("sectors", [], ["s-1"])
    assert second[1] == ["s-1"]
    assert sorted(second[2]) == ["s-1", "s-2"]


def test_RetiradaEInclusaoSimultaneasDoCargoGuardamAListaAnteriorCerta(
    factory: sessionmaker[Session],
) -> None:
    # `c-1` sai de `s-1` enquanto entra em `s-2`: o retirado tambem e travado.
    _run_overlapped(
        factory,
        lambda st: st.sector_job_titles.replace(ADMIN, "s-1", [], 2),
        lambda st: st.sector_job_titles.replace(ADMIN, "s-2", ["c-1"], 1),
    )

    assert _values(factory, "c-1") == [("sectors", ["s-1"], []), ("sectors", [], ["s-2"])]


def test_PrimeirasSubstituicoesSimultaneasContinuamRecusadas(
    factory: sessionmaker[Session],
) -> None:
    # Sem linha de versao, a segunda viola a chave dela: 412, e so a primeira deixa item.
    with pytest.raises(PreconditionFailedError):
        _run_overlapped(
            factory,
            lambda st: st.types.replace(ADMIN, PropertyType.HEADQUARTERS, ["s-1"], 1),
            lambda st: st.types.replace(ADMIN, PropertyType.HEADQUARTERS, ["s-2"], 1),
        )

    assert {entry.id.split("-")[0] for entry in stored_entries(factory)} == {"primeiro"}


def test_CargaSemHistoricoNaoDeixaItem(factory: sessionmaker[Session]) -> None:
    PostgresSectorRepository(factory).save(
        Sector.new("s-9", "Lazer", SectorType.SUPPORT, NOW, code="SET-9"), NO_HISTORY
    )

    assert stored_entries(factory) == []
