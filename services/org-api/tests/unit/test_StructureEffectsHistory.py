"""Historico dos efeitos automaticos da SPEC-010 (FR-025, cenario 3.5), sobre SQLite.

A lista de cargos retirada do setor inativado e os cargos religados pela inativacao ou pela
exclusao do superior gravam os itens da SPEC-012 na mesma transacao, antes do cancelamento
dos convites.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import count

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from structure_write_support import (
    EFFECT_OPERATIONS,
    SEEDED_ENTRY_ID,
    StructureServices,
    entry_summary,
    seed_structure,
    stored_entries,
    stored_rows,
)

from org_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)


@pytest.fixture
def factory() -> Iterator[sessionmaker[Session]]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)
    seed_structure(session_factory)
    try:
        yield session_factory
    finally:
        engine.dispose()


@pytest.mark.parametrize("operation", EFFECT_OPERATIONS)
def test_OEfeitoGravaItemEmCadaRegistroAtingido(
    factory: sessionmaker[Session], operation: str
) -> None:
    arrange, run, expected = EFFECT_OPERATIONS[operation]
    arrange(factory)
    numbers = count(1)

    run(StructureServices(factory, lambda: f"item-{next(numbers)}"))

    assert [entry_summary(entry) for entry in stored_entries(factory)] == expected


@pytest.mark.parametrize("operation", EFFECT_OPERATIONS)
def test_FalhaNoHistoricoDesfazAOperacaoENaoCancelaConvites(
    factory: sessionmaker[Session], operation: str
) -> None:
    arrange, run, _ = EFFECT_OPERATIONS[operation]
    arrange(factory)
    before = stored_rows(factory)
    services = StructureServices(factory, lambda: SEEDED_ENTRY_ID)

    with pytest.raises(IntegrityError):
        run(services)

    assert stored_rows(factory) == before
    assert services.canceller.requests == []
