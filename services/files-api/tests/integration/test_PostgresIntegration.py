"""Repositorio de arquivos e migrations contra um PostgreSQL de verdade (TASK-ARQ-001).

Os testes de unidade usam SQLite, que ignora o `SELECT ... FOR UPDATE`. Aqui o
bloqueio da linha do arquivo e exercitado com duas conexoes ao mesmo tempo: a rotina
de orfaos e o vinculo nao podem se cruzar (ponto 3 da revisao do PR #51).

Os testes so rodam com `FILES_POSTGRES_URL` apontando para um PostgreSQL em que o
usuario possa criar bancos, por exemplo o da TASK-INFRA-003:
`postgresql://usuario:senha@localhost:5432/postgres`. Cada teste cria e apaga o
proprio banco.
"""

from __future__ import annotations

import io
import os
import threading
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from PIL import Image
from sqlalchemy import Engine, event, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from files_api.application.file_contents import FileContents, reprocessed_key
from files_api.application.ports.file_repository import FileSearch, FileSortBy
from files_api.application.ports.malware_scanner import ScanResult, ScanVerdict
from files_api.application.quarantine import QuarantineVerification
from files_api.domain.file import (
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.infrastructure.content_validators import default_content_validators
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.database.models import FileLinkModel, FileModel
from files_api.infrastructure.repositories import PostgresFileRepository

ADMIN_URL = os.environ.get("FILES_POSTGRES_URL", "")

pytestmark = pytest.mark.skipif(
    not ADMIN_URL,
    reason="Defina FILES_POSTGRES_URL com um PostgreSQL de pe para rodar.",
)

SERVICE_ROOT = Path(__file__).resolve().parents[2]
CREATED_AT = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)
NOW = CREATED_AT + timedelta(days=3)
CUTOFF = NOW - timedelta(hours=24)
# Tempo que uma operacao bloqueada precisa ficar parada para contar como "esperando".
BLOCKED_FOR = 0.5
TIMEOUT = 10


@dataclass
class Database:
    url: str
    engine: Engine
    session_factory: sessionmaker[Session]
    repository: PostgresFileRepository


def _alembic(database_url: str, monkeypatch: pytest.MonkeyPatch) -> Config:
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@pytest.fixture
def empty_database() -> Iterator[str]:
    """Banco novo e vazio; e apagado no fim do teste."""

    admin_url = make_url(create_database_engine(ADMIN_URL).url)
    name = f"files_test_{uuid.uuid4().hex[:12]}"
    admin = create_database_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f'CREATE DATABASE "{name}"'))
    try:
        yield admin_url.set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        admin.dispose()


@pytest.fixture
def database(empty_database: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Database]:
    """Banco com as migrations aplicadas, como no ambiente hospedado."""

    command.upgrade(_alembic(empty_database, monkeypatch), "head")
    engine = create_database_engine(empty_database)
    session_factory = create_session_factory(engine)
    try:
        yield Database(
            empty_database, engine, session_factory, PostgresFileRepository(session_factory)
        )
    finally:
        engine.dispose()


def _record(file_id: str = "file-1", created_at: datetime = CREATED_AT) -> FileRecord:
    # Foto da propriedade: a finalidade vinculada e sujeita a rotina de orfaos (SPEC-001, D1).
    return FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=FileContentType.JPEG, size_bytes=1024, purpose=FilePurpose.PROPERTY_PHOTO
        ),
        uploaded_by_id="user-1",
        now=created_at,
    )


def _link(file_id: str = "file-1") -> FileLink:
    return FileLink(file_id, "property", "prop-1", NOW)


class _Background:
    """Executa uma operacao em outra thread (e outra conexao) e guarda o resultado."""

    def __init__(self, target) -> None:
        self.result: object = None
        self.error: BaseException | None = None
        self._thread = threading.Thread(target=self._run, args=(target,), daemon=True)
        self._thread.start()

    def _run(self, target) -> None:
        try:
            self.result = target()
        except BaseException as exc:  # noqa: BLE001
            self.error = exc

    def is_waiting(self) -> bool:
        self._thread.join(BLOCKED_FOR)
        return self._thread.is_alive()

    def wait(self) -> object:
        self._thread.join(TIMEOUT)
        assert not self._thread.is_alive(), "a operacao nao terminou"
        if self.error is not None:
            raise self.error
        return self.result


# Migrations


def test_MigrationsCriamAsTabelasDosModelosEVoltam(
    empty_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _alembic(empty_database, monkeypatch)
    engine = create_database_engine(empty_database)
    try:
        command.upgrade(config, "head")
        inspector = inspect(engine)
        for table in Base.metadata.sorted_tables:
            migrated = {column["name"] for column in inspector.get_columns(table.name)}
            assert migrated == {column.name for column in table.columns}, table.name

        command.downgrade(config, "base")
        assert set(inspect(engine).get_table_names()) == {"alembic_version"}
    finally:
        engine.dispose()


def test_MigrationDosVinculosPreencheAJanelaDosRegistrosExistentes(
    empty_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _alembic(empty_database, monkeypatch)
    command.upgrade(config, "20261010_arq001a")
    engine = create_database_engine(empty_database)
    try:
        with engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO files (id, content_type, size_bytes, purpose, status,"
                    " storage_key, uploaded_by_id, uploaded_at, updated_at) VALUES"
                    " ('antigo', 'image/jpeg', 10, 'general', 'released', 'antigo',"
                    " 'user-1', :at, :at)"
                ),
                {"at": CREATED_AT},
            )

        command.upgrade(config, "head")

        record = PostgresFileRepository(create_session_factory(engine)).get_by_id("antigo")
        assert record.unlinked_at == CREATED_AT
    finally:
        engine.dispose()


# Repositorio


def test_DesvincularGravaSoAJanelaDoOrfao(database: Database) -> None:
    repository = database.repository
    repository.save(_record())
    repository.add_link(_link())
    stale = repository.get_by_id("file-1")
    repository.save(replace(stale, status=FileStatus.REMOVED, updated_at=NOW))
    later = NOW + timedelta(hours=1)

    assert repository.remove_link("file-1", "property", "prop-1", later) is True

    saved = repository.get_by_id("file-1")
    assert saved.status is FileStatus.REMOVED
    assert saved.unlinked_at == later


def test_FalhaNoArmazenamentoDesfazARemocao(database: Database) -> None:
    repository = database.repository
    repository.save(_record())

    def fail(_: str) -> None:
        raise ConnectionError

    with pytest.raises(ConnectionError):
        repository.remove_orphan("file-1", CUTOFF, NOW, fail)

    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED
    assert [record.file_id for record in repository.list_orphans(CUTOFF)] == ["file-1"]


# Concorrencia (ponto 3 da revisao)


def test_VinculoQueChegaDuranteARemocaoEsperaERecebeArquivoRemovido(
    database: Database,
) -> None:
    repository = database.repository
    repository.save(_record())
    deleting = threading.Event()
    finish_delete = threading.Event()
    deleted: list[str] = []

    def slow_delete(storage_key: str) -> None:
        deleting.set()
        assert finish_delete.wait(TIMEOUT)
        deleted.append(storage_key)

    cleanup = _Background(lambda: repository.remove_orphan("file-1", CUTOFF, NOW, slow_delete))
    assert deleting.wait(TIMEOUT)

    # A rotina esta apagando o objeto com a linha bloqueada: o vinculo espera.
    link = _Background(lambda: repository.add_link(_link()))
    assert link.is_waiting()

    finish_delete.set()
    assert cleanup.wait() is True
    assert link.wait() is False
    assert deleted == ["file-1"]
    assert repository.get_by_id("file-1").status is FileStatus.REMOVED
    assert repository.has_links("file-1") is False


def test_RemocaoQueChegaDuranteOVinculoEsperaENaoApaga(database: Database) -> None:
    # O vinculo esta sendo gravado (linha bloqueada, ainda sem commit) quando a rotina
    # chega. Depois do commit, a rotina precisa enxergar o vinculo novo, e nao a foto
    # do banco de antes de esperar.
    repository = database.repository
    repository.save(_record())
    deleted: list[str] = []

    with database.session_factory.begin() as session:
        session.scalar(select(FileModel).where(FileModel.id == "file-1").with_for_update())
        session.add(FileLinkModel.create(_link()))
        session.flush()

        cleanup = _Background(
            lambda: repository.remove_orphan("file-1", CUTOFF, NOW, deleted.append)
        )
        assert cleanup.is_waiting()

    assert cleanup.wait() is False
    assert deleted == []
    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED
    assert repository.has_links("file-1") is True


def test_RemocaoQueChegaDuranteODesvinculoEnxergaAJanelaNova(database: Database) -> None:
    # O desvinculo recomeca a janela do orfao. A rotina que esperou por ele nao pode
    # usar a janela antiga, que ja tinha passado das 24 horas.
    repository = database.repository
    repository.save(_record())
    repository.add_link(_link())
    deleted: list[str] = []

    with database.session_factory.begin() as session:
        session.scalar(select(FileModel).where(FileModel.id == "file-1").with_for_update())
        session.execute(text("DELETE FROM file_links WHERE file_id = 'file-1'"))
        session.execute(
            text("UPDATE files SET unlinked_at = :now, updated_at = :now WHERE id = 'file-1'"),
            {"now": NOW},
        )

        cleanup = _Background(
            lambda: repository.remove_orphan("file-1", CUTOFF, NOW, deleted.append)
        )
        assert cleanup.is_waiting()

    assert cleanup.wait() is False
    assert deleted == []
    assert repository.get_by_id("file-1").unlinked_at == NOW


def test_VinculosSimultaneosDoMesmoRecursoNaoDuplicam(database: Database) -> None:
    repository = database.repository
    repository.save(_record())
    start = threading.Barrier(8)

    def link() -> bool:
        start.wait(TIMEOUT)
        return repository.add_link(_link())

    calls = [_Background(link) for _ in range(8)]

    assert [call.wait() for call in calls] == [True] * 8
    with database.session_factory() as session:
        assert len(session.scalars(select(FileLinkModel)).all()) == 1


def test_RotinaEDesvinculoEmSequenciaRapidaNaoApagamArquivoEmUso(database: Database) -> None:
    # Muitas rodadas de desvincular e vincular de novo enquanto a rotina roda: o arquivo
    # sempre tem vinculo ou janela nova, entao nunca pode ser apagado.
    repository = database.repository
    repository.save(_record())
    repository.add_link(_link())
    deleted: list[str] = []
    stop = threading.Event()

    def churn() -> None:
        while not stop.is_set():
            repository.remove_link("file-1", "property", "prop-1", NOW)
            repository.add_link(_link())

    def cleanup_loop() -> None:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            repository.remove_orphan("file-1", CUTOFF, NOW, deleted.append)
        stop.set()

    worker = _Background(churn)
    _Background(cleanup_loop).wait()
    worker.wait()

    assert deleted == []
    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED


# Quarentena (TASK-ARQ-002): resultado da varredura e prazo de 15 minutos nao se cruzam.


class _MemoryStorage:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def read(self, storage_key: str) -> bytes | None:
        return self.objects.get(storage_key)

    def write(self, storage_key: str, content: bytes, content_type: str) -> None:
        self.objects[storage_key] = content

    def delete(self, storage_key: str) -> None:
        self.objects.pop(storage_key, None)


def _quarantine(repository: PostgresFileRepository, scanner, clock):
    """Quarentena com o repositorio PostgreSQL e os buckets em memoria."""

    quarantine, released, events = _MemoryStorage(), _MemoryStorage(), []

    class Events:
        def record(self, event) -> None:
            events.append(event)

    verification = QuarantineVerification(
        repository=repository,
        contents=FileContents(quarantine=quarantine, released=released),
        validators=default_content_validators(),
        scanner=scanner,
        security_events=Events(),
        clock=clock,
    )
    return verification, quarantine, released, events


class _NoResponse:
    def __init__(self) -> None:
        self.requests: list[str] = []

    def request_scan(self, request, on_result) -> None:
        self.requests.append(request.file_id)


def _jpeg() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (16, 16), (30, 30, 200)).save(output, format="JPEG")
    return output.getvalue()


def test_VarreduraPedidaEPersistidaComAMigrationDaQuarentena(database: Database) -> None:
    columns = {c["name"] for c in inspect(database.engine).get_columns("files")}
    assert "scan_requested_at" in columns

    scanner = _NoResponse()
    verification, quarantine, _, _ = _quarantine(database.repository, scanner, lambda: NOW)
    database.repository.save(_record())
    quarantine.write("file-1", _jpeg(), "image/jpeg")

    verification.verify("file-1")

    saved = database.repository.get_by_id("file-1")
    assert saved.scan_requested_at == NOW
    assert saved.status is FileStatus.QUARANTINED
    assert [r.file_id for r in database.repository.list_awaiting_verification()] == []


def test_AprovacaoQueChegaDuranteARemocaoPorPrazoNaoLibera(database: Database) -> None:
    from files_api.application.ports.malware_scanner import ScanResult, ScanVerdict

    now = [NOW]
    verification, quarantine, released, _ = _quarantine(
        database.repository, _NoResponse(), lambda: now[0]
    )
    database.repository.save(_record())
    quarantine.write("file-1", _jpeg(), "image/jpeg")
    verification.verify("file-1")
    assert reprocessed_key("file-1") in quarantine.objects

    # A rotina do prazo bloqueou a linha e esta removendo, ainda sem commit, quando
    # a aprovacao chega dentro do prazo. A aprovacao espera e encontra o arquivo
    # ja removido: nada e publicado.
    with database.session_factory.begin() as session:
        model = session.scalar(select(FileModel).where(FileModel.id == "file-1").with_for_update())
        model.status = FileStatus.REMOVED.value

        approval = _Background(
            lambda: verification.apply_scan_result(ScanResult("file-1", ScanVerdict.APPROVED))
        )
        assert approval.is_waiting()

    assert approval.wait() is None
    assert released.objects == {}
    assert database.repository.get_by_id("file-1").status is FileStatus.REMOVED


def test_PrazoQueVenceDuranteALiberacaoNaoRemoveOLiberado(database: Database) -> None:
    now = [NOW]
    verification, quarantine, _, events = _quarantine(
        database.repository, _NoResponse(), lambda: now[0]
    )
    database.repository.save(_record())
    quarantine.write("file-1", _jpeg(), "image/jpeg")
    verification.verify("file-1")
    now[0] = NOW + timedelta(minutes=10)

    # A liberacao bloqueou a linha; o relogio passa dos 15 minutos e a rotina do prazo
    # roda enquanto isso. Ela espera, ve o arquivo ja liberado e nao o remove.
    with database.session_factory.begin() as session:
        session.scalar(select(FileModel).where(FileModel.id == "file-1").with_for_update())
        session.execute(
            text("UPDATE files SET status = 'released', updated_at = :now WHERE id = 'file-1'"),
            {"now": now[0]},
        )
        now[0] = NOW + timedelta(minutes=16)
        expiry = _Background(verification.expire_pending_scans)
        assert expiry.is_waiting()

    assert expiry.wait() == []
    assert database.repository.get_by_id("file-1").status is FileStatus.RELEASED
    assert events == []

    # Um resultado atrasado para o arquivo ja liberado tambem e ignorado.
    late = verification.apply_scan_result(ScanResult("file-1", ScanVerdict.REJECTED))
    assert late is None


def test_VerificacoesSimultaneasPedemUmaSoVarredura(database: Database) -> None:
    scanner = _NoResponse()
    verification, quarantine, _, _ = _quarantine(database.repository, scanner, lambda: NOW)
    database.repository.save(_record())
    quarantine.write("file-1", _jpeg(), "image/jpeg")
    start = threading.Barrier(6)

    def verify():
        start.wait(TIMEOUT)
        return verification.verify("file-1").outcome.value

    calls = [_Background(verify) for _ in range(6)]
    outcomes = sorted(call.wait() for call in calls)

    assert outcomes.count("scan_requested") == 1
    assert outcomes.count("already_handled") == 5
    assert scanner.requests == ["file-1"]


# Busca (TASK-ARQ-004)


def _named(file_id: str, name: str | None, status: FileStatus = FileStatus.RELEASED) -> FileRecord:
    record = FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=FileContentType.JPEG,
            size_bytes=1024,
            purpose=FilePurpose.GENERAL,
            name=name,
        ),
        uploaded_by_id="user-1",
        now=CREATED_AT,
    )
    return replace(record, status=status)


def _search_ids(repository: PostgresFileRepository, **overrides) -> list[str]:
    values = {
        "status": FileStatus.RELEASED,
        "excluded_purposes": frozenset({FilePurpose.PROFILE_PHOTO}),
        "search_text": None,
        "content_type": None,
        "uploaded_by_id": None,
        "uploaded_from": None,
        "uploaded_to": None,
        "sort_by": FileSortBy.NAME,
        "descending": False,
        "offset": 0,
        "limit": 20,
    }
    values.update(overrides)
    return [record.file_id for record in repository.search(FileSearch(**values)).items]


def test_BuscaNoPostgresSemCaixaComCuringasLiteraisESemNomePorUltimo(
    database: Database,
) -> None:
    # O SQLite dos testes de unidade traduz o ILIKE e o NULLS LAST; aqui vale o do banco.
    repository = database.repository
    repository.save(_named("f-1", "Relatório A_100%.jpg"))
    repository.save(_named("f-2", "relatório B-1000.jpg"))
    repository.save(_named("f-3", None))
    repository.save(_named("f-4", "RELATÓRIO.jpg", status=FileStatus.QUARANTINED))

    assert _search_ids(repository, search_text="RELATÓRIO") == ["f-1", "f-2"]
    assert _search_ids(repository, search_text="_100%") == ["f-1"]
    assert _search_ids(repository) == ["f-1", "f-2", "f-3"]
    assert _search_ids(repository, descending=True) == ["f-2", "f-1", "f-3"]


# SPEC-001 (T082): lote das URLs de leitura (R9) e responsaveis pelo envio (R7).


def test_LoteDeCemArquivosFazUmaConsultaAoBanco(database: Database) -> None:
    for index in range(100):
        database.repository.save(_named(f"f-{index}", "foto.jpg"))
    database.repository.add_link(FileLink("f-7", "userProfile", "user-1", NOW))
    statements: list[str] = []

    @event.listens_for(database.engine, "before_cursor_execute")
    def record(_conn, _cursor, statement, *_rest) -> None:
        statements.append(statement)

    batch = database.repository.get_batch([f"f-{index}" for index in range(100)], "userProfile")

    assert len(statements) == 1
    assert len(batch) == 100
    assert [file_id for file_id, item in batch.items() if item.linked] == ["f-7"]


def test_ResponsaveisPeloEnvioUsamOIndice(database: Database) -> None:
    # Como em producao: muitas fotos liberadas e poucos arquivos da biblioteca.
    with database.engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO files (id, content_type, size_bytes, purpose, status, storage_key,
                                   uploaded_by_id, uploaded_at, updated_at, unlinked_at)
                SELECT 'f-' || n, 'image/jpeg', 1000,
                       CASE WHEN n % 20 = 0 THEN 'general' ELSE 'profilePhoto' END,
                       'released', 'f-' || n, 'user-' || (n / 20) % 30,
                       now() + n * interval '1 second', now(), now()
                FROM generate_series(1, 20000) AS n
                """
            )
        )
    statements: list[tuple[str, object]] = []

    @event.listens_for(database.engine, "before_cursor_execute")
    def record(_conn, _cursor, statement, parameters, *_rest) -> None:
        statements.append((statement, parameters))

    page = database.repository.list_uploaders(FileStatus.RELEASED, FilePurpose.GENERAL, 0, 20)
    event.remove(database.engine, "before_cursor_execute", record)

    # O ultimo arquivo da biblioteca e do `user-10`: 20000 / 20 % 30.
    assert page.user_ids[0] == "user-10"
    assert (len(page.user_ids), page.total_items) == (20, 30)
    assert len(statements) == 2
    with database.engine.connect() as connection:
        connection.exec_driver_sql("ANALYZE files")
        for statement, parameters in statements:
            plan = connection.exec_driver_sql(f"EXPLAIN {statement}", parameters).scalars().all()
            assert any("ix_files_uploaders" in line for line in plan), "\n".join(plan)
