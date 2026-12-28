"""Falha ao gravar o item do historico, em SQLite (SPEC-012, research D3).

O item e gravado na transacao da alteracao. Uma violacao na tabela do historico segue como
erro: nao vira o 409 de nome repetido nem o 412 de versao vencida. A transacao e a disputa
entre gravacoes rodam no PostgreSQL, em `tests/integration/test_PostgresStructureHistory.py`.
"""

from __future__ import annotations

from collections.abc import Iterator
from itertools import count
from types import SimpleNamespace

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from structure_write_support import (
    OPERATIONS,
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
from org_api.infrastructure.repositories.integrity_errors import violates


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


@pytest.mark.parametrize("operation", OPERATIONS)
def test_OperacaoGravaOsItensDela(factory: sessionmaker[Session], operation: str) -> None:
    run, expected = OPERATIONS[operation]
    numbers = count(1)

    run(StructureServices(factory, lambda: f"item-{next(numbers)}"))

    assert [entry_summary(entry) for entry in stored_entries(factory)] == expected


@pytest.mark.parametrize("operation", OPERATIONS)
def test_ViolacaoNoHistoricoNaoViraRecusaEDesfazAAlteracao(
    factory: sessionmaker[Session], operation: str
) -> None:
    before = stored_rows(factory)

    with pytest.raises(IntegrityError):
        OPERATIONS[operation][0](StructureServices(factory, lambda: SEEDED_ENTRY_ID))

    assert stored_rows(factory) == before


def _error(message: str, constraint: str | None = None) -> IntegrityError:
    cause = Exception(message)
    if constraint is not None:
        cause.diag = SimpleNamespace(constraint_name=constraint)  # type: ignore[attr-defined]

    return IntegrityError("INSERT", {}, cause)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (_error("duplicada", "sectors_normalized_name_key"), True),
        (_error("duplicada", "structure_history_entries_id_key"), False),
        (_error("UNIQUE constraint failed: sectors.normalized_name"), True),
        (_error("UNIQUE constraint failed: structure_history_entries.id"), False),
    ],
    ids=["pg-igual", "pg-outra", "sqlite-igual", "sqlite-outra"],
)
def test_ReconheceARestricaoViolada(error: IntegrityError, expected: bool) -> None:
    assert violates(error, "sectors_normalized_name_key", "sectors.normalized_name") is expected
