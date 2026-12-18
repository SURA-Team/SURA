"""Leitura do historico num PostgreSQL de verdade (SPEC-012, T032).

Cenarios 2.1, 2.2 e 2.6 e SC-005: a ordem com empate no instante, os itens do setor na
propriedade, os filtros, os blocos da exportacao e o tempo da primeira pagina. O repositorio
em memoria, que os testes de contrato usam, e a referencia: os dois respondem igual.

Rodam so quando ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from structure_write_support import seed_structure
from users_api_official_link_stub import OfficialLinkStub, scope_principal

from org_api.api.dependencies import get_history_service, get_permission_resolver
from org_api.application.history_service import HistoryService
from org_api.application.ports.history_repository import HistoryPosition, HistoryQuery
from org_api.domain.history import (
    FieldChange,
    HistoryAction,
    HistoryActor,
    HistoryEntry,
    HistoryFilter,
    HistoryReference,
)
from org_api.domain.permissions import HISTORY_READ, Principal
from org_api.domain.scope import HistoryTarget
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    InMemoryHistoryRepository,
    PostgresHistoryRepository,
    PostgresJobTitleRepository,
    PostgresPropertyRepository,
    PostgresPropertyTypeSectorRepository,
    PostgresSectorRepository,
)
from org_api.main import app

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
# Antes do item que `seed_structure` grava, para o conteudo de `c-off` nao se misturar.
START = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)
FIRST_PAGE_LIMIT_SECONDS = 2

PROPERTY = HistoryQuery(HistoryTarget.PROPERTY, property_id="p-1")
SECTOR = HistoryQuery(HistoryTarget.SECTOR, sector_id="s-1")
JOB_TITLE = HistoryQuery(HistoryTarget.JOB_TITLE, job_title_id="c-1")
PAIR = HistoryQuery(HistoryTarget.PROPERTY_SECTOR, property_id="p-1", sector_id="s-1")
QUERIES = {"property": PROPERTY, "sector": SECTOR, "jobTitle": JOB_TITLE, "propertySector": PAIR}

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
    return create_session_factory(banco)


def _of(query: HistoryQuery, entry_id: str, **values: Any) -> HistoryEntry:
    defaults: dict[str, Any] = {
        "action": HistoryAction.UPDATED,
        "occurred_at": START,
        "actor": HistoryActor("user-010", "Marina Souza"),
    }

    return HistoryEntry(
        entry_id=entry_id,
        target=query.target,
        property_id=query.property_id,
        sector_id=query.sector_id,
        job_title_id=query.job_title_id,
        **{**defaults, **values},
    )


def _record(factory: sessionmaker[Session], entries: list[HistoryEntry]) -> None:
    with factory.begin() as session:
        PostgresHistoryRepository.append(session, entries)


def _ids(entries: tuple[HistoryEntry, ...]) -> list[str]:
    return [entry.entry_id for entry in entries]


def _mixed_entries() -> list[HistoryEntry]:
    """Itens dos quatro registros e de vizinhos deles, varios no mesmo instante e fora da
    ordem do tempo, com zero, um ou dois campos alterados."""

    neighbours = (
        replace(PROPERTY, property_id="p-2"),
        replace(SECTOR, sector_id="s-2"),
        replace(JOB_TITLE, job_title_id="c-2"),
        replace(PAIR, property_id="p-2"),
        replace(PAIR, sector_id="s-2"),
    )
    actions = tuple(HistoryAction)
    changes = (
        FieldChange("name", "Recepção", "Recepção Central"),
        FieldChange("managers", [], ["u-1"], (), (HistoryReference("u-1", None),)),
    )

    return [
        _of(
            query,
            f"item-{number}-{position}",
            occurred_at=START + timedelta(minutes=number * 7 % 5),
            action=actions[number % len(actions)],
            changes=changes[: number % 3],
        )
        for number in range(12)
        for position, query in enumerate((*QUERIES.values(), *neighbours))
    ]


FILTERS = {
    "sem filtro": HistoryFilter(),
    "de": HistoryFilter(occurred_from=START + timedelta(minutes=2)),
    "ate": HistoryFilter(occurred_to=START + timedelta(minutes=2)),
    "um instante": HistoryFilter(START + timedelta(minutes=3), START + timedelta(minutes=3)),
    "acoes": HistoryFilter(actions=(HistoryAction.CREATED, HistoryAction.LINKS_CHANGED)),
    "tudo junto": HistoryFilter(START, START + timedelta(minutes=3), (HistoryAction.UPDATED,)),
    "nada": HistoryFilter(occurred_from=START + timedelta(days=1)),
}


def test_RespondeComoORepositorioEmMemoria(factory: sessionmaker[Session]) -> None:
    entries = _mixed_entries()
    _record(factory, entries)
    postgres = PostgresHistoryRepository(factory)
    memory = InMemoryHistoryRepository()
    memory.append(None, entries)

    for name, query in QUERIES.items():
        for case, wanted in FILTERS.items():
            filtered = replace(query, filter=wanted)
            whole = memory.list_page(filtered, 0, 1000)
            assert whole.items or case == "nada", (name, case)
            assert postgres.list_page(filtered, 0, 1000) == whole, (name, case)
            # A soma das paginas e a lista inteira: nada se repete nem se perde no empate.
            pages = [postgres.list_page(filtered, offset, 5) for offset in range(0, 30, 5)]
            assert tuple(item for page in pages for item in page.items) == whole.items
            assert {page.total_items for page in pages} == {whole.total_items}

            expected, totals = memory.totals(filtered), postgres.totals(filtered)
            assert (totals.items, totals.rows) == (expected.items, expected.rows), (name, case)
            assert _ids(_read_blocks(postgres, filtered, 5)) == _ids(whole.items)


def _read_blocks(
    repository: PostgresHistoryRepository, query: HistoryQuery, size: int
) -> tuple[HistoryEntry, ...]:
    entries: tuple[HistoryEntry, ...] = ()
    after: HistoryPosition | None = None
    while True:
        block = repository.read_block(query, size, after)
        assert len(block.entries) <= size
        entries += block.entries
        if block.next_after is None:
            return entries
        after = block.next_after


def test_EmpateNoInstanteSegueAOrdemDaGravacao(factory: sessionmaker[Session]) -> None:
    _record(factory, [_of(PAIR, f"item-{number}") for number in range(25)])
    repository = PostgresHistoryRepository(factory)
    newest_first = [f"item-{number}" for number in range(24, -1, -1)]

    pages = [repository.list_page(PAIR, offset, 10) for offset in (0, 10, 20)]

    assert [item_id for page in pages for item_id in _ids(page.items)] == newest_first
    assert _ids(_read_blocks(repository, PAIR, 10)) == newest_first


def test_SetorNaPropriedadeJuntaOSetorESoAquelePar(factory: sessionmaker[Session]) -> None:
    _record(
        factory,
        [
            _of(SECTOR, "do-setor"),
            _of(PAIR, "do-par"),
            _of(replace(PAIR, property_id="p-2"), "de-outra-propriedade"),
            _of(replace(PAIR, sector_id="s-2"), "de-outro-setor-do-par"),
            _of(replace(SECTOR, sector_id="s-2"), "de-outro-setor"),
            _of(PROPERTY, "da-propriedade"),
        ],
    )
    repository = PostgresHistoryRepository(factory)

    assert _ids(repository.list_page(PAIR, 0, 20).items) == ["do-par", "do-setor"]
    assert _ids(repository.list_page(SECTOR, 0, 20).items) == ["do-setor"]
    assert _ids(repository.list_page(PROPERTY, 0, 20).items) == ["da-propriedade"]


def test_ItemGravadoDuranteAExportacaoNaoEntraNoArquivo(factory: sessionmaker[Session]) -> None:
    _record(factory, [_of(PAIR, f"item-{number}") for number in range(4)])
    repository = PostgresHistoryRepository(factory)
    totals = repository.totals(PAIR)
    first = repository.read_block(PAIR, 2, last_sequence=totals.last_sequence)

    # Um item com o instante no meio do que ainda falta ler.
    _record(factory, [_of(PAIR, "novo", occurred_at=START - timedelta(minutes=1))])
    second = repository.read_block(PAIR, 2, first.next_after, totals.last_sequence)
    rest = repository.read_block(PAIR, 2, second.next_after, totals.last_sequence)

    assert _ids(first.entries + second.entries + rest.entries) == [
        "item-3",
        "item-2",
        "item-1",
        "item-0",
    ]


class _HistoryReaderResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return scope_principal("SE", HISTORY_READ)


@pytest.fixture
def many_entries(banco: Engine, factory: sessionmaker[Session]) -> sessionmaker[Session]:
    """1.000 itens em cada registro consultado, entre 30.000 de outros registros."""

    seed_structure(factory)
    changes = (FieldChange("name", "Recepção", "Recepção Central"),)
    for name, query in QUERIES.items():
        _record(
            factory,
            [
                _of(
                    query,
                    f"{name}-{number}",
                    occurred_at=START + timedelta(minutes=number),
                    changes=changes,
                )
                for number in range(1000)
            ],
        )
        for block in range(5):
            _record(
                factory,
                [
                    _of(
                        replace(
                            query,
                            property_id=query.property_id and f"p-{number % 50 + 10}",
                            sector_id=query.sector_id and f"s-{number % 50 + 10}",
                            job_title_id=query.job_title_id and f"c-{number % 50 + 10}",
                        ),
                        f"outro-{name}-{block}-{number}",
                        occurred_at=START + timedelta(minutes=number),
                    )
                    for number in range(1500)
                ],
            )
    with banco.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text("ANALYZE structure_history_entries"))

    return factory


def test_PrimeiraPaginaComMilItensEmAteDoisSegundos(many_entries: sessionmaker[Session]) -> None:
    factory = many_entries
    service = HistoryService(
        history=PostgresHistoryRepository(factory),
        properties=PostgresPropertyRepository(factory),
        sectors=PostgresSectorRepository(factory),
        type_sectors=PostgresPropertyTypeSectorRepository(factory),
        job_titles=PostgresJobTitleRepository(factory),
        official_links=OfficialLinkStub(),
        audit_trail=InMemoryAuditTrail(),
        export_max_items=50_000,
    )
    app.dependency_overrides[get_history_service] = lambda: service
    app.dependency_overrides[get_permission_resolver] = _HistoryReaderResolver
    urls = {
        "property": ("/api/v1/properties/p-1/history", 1000),
        "sector": ("/api/v1/sectors/s-1/history", 1000),
        "jobTitle": ("/api/v1/job-titles/c-1/history", 1000),
        "propertySector": ("/api/v1/properties/p-1/sectors/s-1/history", 2000),
    }
    try:
        with TestClient(app) as client:
            for name, (url, total) in urls.items():
                started = time.perf_counter()
                response = client.get(url, headers={"Authorization": "Bearer token"})
                elapsed = time.perf_counter() - started

                assert response.status_code == 200, response.text
                assert len(response.json()["data"]["items"]) == 20
                assert response.json()["data"]["pagination"]["totalItems"] == total
                print(f"primeira pagina, {name}: {elapsed * 1000:.1f} ms")
                assert elapsed < FIRST_PAGE_LIMIT_SECONDS, name
    finally:
        app.dependency_overrides.clear()


def test_ConsultaUsaOsIndicesParciais(banco: Engine, many_entries: sessionmaker[Session]) -> None:
    repository = PostgresHistoryRepository(many_entries)
    indexes = {
        "property": ("ix_structure_history_entries_property",),
        "sector": ("ix_structure_history_entries_sector",),
        "jobTitle": ("ix_structure_history_entries_job_title",),
        "propertySector": (
            "ix_structure_history_entries_sector",
            "ix_structure_history_entries_property_sector",
        ),
    }

    for name, query in QUERIES.items():
        for plan in _plans(banco, lambda query=query: repository.list_page(query, 0, 20)):
            print(name, plan, sep="\n")
            assert "Seq Scan" not in plan
            for index in indexes[name]:
                assert f"{index} " in plan or plan.endswith(index), plan


def _plans(banco: Engine, read: Any) -> list[str]:
    """O plano de cada consulta que a leitura executa, com os mesmos parametros."""

    statements: list[tuple[str, Any]] = []

    def capture(*args: Any) -> None:
        statements.append((args[2], args[3]))

    event.listen(banco, "before_cursor_execute", capture)
    try:
        read()
    finally:
        event.remove(banco, "before_cursor_execute", capture)

    assert len(statements) == 2
    with banco.connect() as connection:
        return [
            "\n".join(
                row[0]
                for row in connection.exec_driver_sql(
                    f"EXPLAIN (ANALYZE, COSTS OFF) {statement}", parameters
                )
            )
            for statement, parameters in statements
        ]
