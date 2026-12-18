"""Gravacao do historico na sessao recebida (SPEC-012, T007; research D1 e D3)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlalchemy import event, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
)
from org_api.domain.scope import HistoryTarget
from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.database.models import StructureHistoryEntryModel
from org_api.infrastructure.repositories import (
    InMemoryHistoryRepository,
    PostgresHistoryRepository,
)

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)


def _entry(entry_id: str, **changes) -> HistoryEntry:
    values = {
        "entry_id": entry_id,
        "target": HistoryTarget.PROPERTY_SECTOR,
        "action": HistoryAction.MANAGERS_CHANGED,
        "occurred_at": NOW,
        "actor": HistoryActor("user-1", None),
        "changes": (
            FieldChange("managers", ["user-2"], [], (HistoryReference("user-2", "Ana"),), ()),
        ),
        "origin": HistoryOrigin.PROPERTY_INACTIVATED,
        "property_id": "p-1",
        "sector_id": "s-1",
    }

    return HistoryEntry(**{**values, **changes})


@pytest.fixture
def sessions() -> sessionmaker[Session]:
    engine = create_database_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)

    return create_session_factory(engine)


def _stored(sessions: sessionmaker[Session]) -> list[HistoryEntry]:
    with sessions() as session:
        models = session.scalars(
            select(StructureHistoryEntryModel).order_by(StructureHistoryEntryModel.sequence)
        )
        return [model.to_domain() for model in models]


def test_GravaOsItensNaOrdemEOsDevolveIguais(sessions: sessionmaker[Session]) -> None:
    job_title = _entry(
        "a",
        target=HistoryTarget.JOB_TITLE,
        action=HistoryAction.CREATED,
        changes=(),
        origin=None,
        property_id=None,
        sector_id=None,
        job_title_id="c-1",
    )

    with sessions.begin() as session:
        PostgresHistoryRepository.append(session, [_entry("b"), job_title])

    assert _stored(sessions) == [_entry("b"), job_title]


def test_InsereEmLoteNumaInstrucaoSo(sessions: sessionmaker[Session]) -> None:
    executions: list[bool] = []

    with sessions.begin() as session:
        event.listen(
            session.get_bind(),
            "before_cursor_execute",
            lambda conn, cursor, sql, params, context, many: executions.append(many),
        )
        PostgresHistoryRepository.append(session, [_entry(f"item-{n}") for n in range(300)])

    assert executions == [True]
    with sessions() as session:
        assert session.scalar(select(func.count()).select_from(StructureHistoryEntryModel)) == 300


def test_ItemSomeComATransacaoDesfeita(sessions: sessionmaker[Session]) -> None:
    with pytest.raises(RuntimeError), sessions.begin() as session:
        PostgresHistoryRepository.append(session, [_entry("a")])
        raise RuntimeError

    assert _stored(sessions) == []


def test_SemItensNaoGravaNada(sessions: sessionmaker[Session]) -> None:
    with sessions.begin() as session:
        PostgresHistoryRepository.append(session, ())

    assert _stored(sessions) == []


def test_ItemComAChaveDeOutroRegistroERecusado(sessions: sessionmaker[Session]) -> None:
    with pytest.raises(IntegrityError), sessions.begin() as session:
        PostgresHistoryRepository.append(session, [_entry("a", job_title_id="c-1")])


def test_MemoriaGuardaOsItensNaOrdemDeGravacao() -> None:
    repository = InMemoryHistoryRepository()

    repository.append(None, [_entry("b"), _entry("a")])
    repository.append(None, [_entry("c")])

    assert [entry.entry_id for entry in repository.entries] == ["b", "a", "c"]


@pytest.mark.parametrize("repository", [PostgresHistoryRepository, InMemoryHistoryRepository])
def test_RepositorioNaoTemMetodoDeAlterarNemDeExcluir(repository: type) -> None:
    """Cenario 1.7: so a insercao escreve. Metodo novo de leitura entra nesta lista."""

    public = {name for name in vars(repository) if not name.startswith("_")}

    assert public <= {"append", "entries", "list_page", "totals", "read_block"}
