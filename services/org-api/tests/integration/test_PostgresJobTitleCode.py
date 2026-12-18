"""Codigo do cargo e migration contra um PostgreSQL de verdade (TASK-ORG-004).

O SQLite dos testes unitarios nao tem SEQUENCE. Estes testes rodam so quando
ORG_TEST_POSTGRES_URL aponta para um banco vazio e descartavel, por exemplo:

    ORG_TEST_POSTGRES_URL=postgresql+psycopg://postgres@127.0.0.1:55432/org_test \
        python -m pytest tests/integration
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from sqlalchemy import text

from org_api.application.errors import JobTitleAlreadyExistsError
from org_api.application.job_title_service import JobTitleService
from org_api.domain.job_title import JobTitleData
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.database import (
    JOB_TITLE_CODE_SEQUENCE_NAME,
    create_database_engine,
    create_session_factory,
)
from org_api.infrastructure.repositories import (
    PostgresCodeSequence,
    PostgresJobTitleRepository,
)

POSTGRES_URL = os.environ.get("ORG_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina ORG_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)

ADMIN = Principal(
    user_id="user-1",
    permissions=tuple(
        GrantedPermission(code)
        for code in (JOB_TITLES_READ, JOB_TITLES_CREATE, JOB_TITLES_UPDATE, JOB_TITLES_DELETE)
    ),
)


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def banco(monkeypatch: pytest.MonkeyPatch) -> Iterator[object]:
    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield engine
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")


def _service(engine) -> JobTitleService:
    session_factory = create_session_factory(engine)

    return JobTitleService(
        repository=PostgresJobTitleRepository(session_factory),
        code_sequence=PostgresCodeSequence(session_factory, JOB_TITLE_CODE_SEQUENCE_NAME),
        audit_trail=InMemoryAuditTrail(),
        cancellations=build_cancellations(),
        history_recorder=history_recorder(),
    )


def test_SequenceEntregaNumerosCrescentes(banco) -> None:
    sequence = PostgresCodeSequence(create_session_factory(banco), JOB_TITLE_CODE_SEQUENCE_NAME)

    assert [sequence.next_value() for _ in range(3)] == [1, 2, 3]


def test_NumeroConsumidoEmTransacaoDesfeitaNaoEReutilizado(banco) -> None:
    session_factory = create_session_factory(banco)
    sequence = PostgresCodeSequence(session_factory, JOB_TITLE_CODE_SEQUENCE_NAME)
    assert sequence.next_value() == 1

    with session_factory() as session:
        session.execute(text(f"select nextval('{JOB_TITLE_CODE_SEQUENCE_NAME}')"))
        session.rollback()

    assert sequence.next_value() == 3


def test_ChamadasSimultaneasNuncaRepetemONumero(banco) -> None:
    sequence = PostgresCodeSequence(create_session_factory(banco), JOB_TITLE_CODE_SEQUENCE_NAME)

    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: sequence.next_value(), range(200)))

    assert len(set(values)) == 200


def test_CadastroPeloServicoGravaOCodigoENomeRepetidoNaoConsomeNumero(banco) -> None:
    service = _service(banco)

    first = service.create(ADMIN, JobTitleData(name="Recepcionista"))
    with pytest.raises(JobTitleAlreadyExistsError):
        service.create(ADMIN, JobTitleData(name="recepcionísta"))
    second = service.create(ADMIN, JobTitleData(name="Camareira"))

    assert (first.code, second.code) == ("CAR-0001", "CAR-0002")


def test_CadastrosSimultaneosDoMesmoNomeCriamSoUmCargo(banco) -> None:
    service = _service(banco)

    def create(_: int) -> str:
        try:
            service.create(ADMIN, JobTitleData(name="Recepcionista"))
        except JobTitleAlreadyExistsError:
            return "recusado"
        return "criado"

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(create, range(8)))

    assert results.count("criado") == 1
    assert results.count("recusado") == 7


def test_DowngradeRemoveATabelaEASequence(banco, monkeypatch) -> None:
    command.downgrade(_alembic(), "base")

    with banco.connect() as connection:
        sequence = connection.scalar(
            text("select count(*) from pg_class where relname = :name and relkind = 'S'"),
            {"name": JOB_TITLE_CODE_SEQUENCE_NAME},
        )
        table = connection.scalar(text("select to_regclass('public.job_titles')"))

    assert sequence == 0
    assert table is None
    command.upgrade(_alembic(), "head")
