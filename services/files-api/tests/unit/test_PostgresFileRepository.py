"""Repositorio SQL de arquivos, exercitado em SQLite em memoria."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

from sqlalchemy.pool import StaticPool

from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from files_api.infrastructure.repositories import (
    InMemoryFileRepository,
    PostgresFileRepository,
)

NOW = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


def _repository() -> PostgresFileRepository:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return PostgresFileRepository(create_session_factory(engine))


def _record(file_id: str = "file-1", name: str | None = "fachada.jpg") -> FileRecord:
    return FileRecord.create(
        file_id=file_id,
        data=NewFile(
            content_type=FileContentType.JPEG,
            size_bytes=10_485_760,
            purpose=FilePurpose.GENERAL,
            name=name,
        ),
        uploaded_by_id="user-1",
        now=NOW,
    )


def test_SalvaELeORegistroCompleto() -> None:
    repository = _repository()
    record = _record()

    repository.save(record)

    assert repository.get_by_id("file-1") == record
    assert repository.get_by_id("file-2") is None


def test_RegistroSemNomeVoltaSemNome() -> None:
    repository = _repository()

    repository.save(_record(name=None))

    assert repository.get_by_id("file-1").name is None


def test_SalvarDeNovoAtualizaSituacao() -> None:
    repository = _repository()
    record = _record()
    repository.save(record)
    later = datetime(2026, 10, 10, 12, 5, tzinfo=UTC)

    repository.save(replace(record, status=FileStatus.REMOVED, updated_at=later))

    saved = repository.get_by_id("file-1")
    assert saved.status is FileStatus.REMOVED
    assert saved.updated_at == later
    assert saved.uploaded_at == NOW


def test_RepositorioEmMemoriaTemOMesmoComportamento() -> None:
    record = _record()
    repository = InMemoryFileRepository([record])

    assert repository.get_by_id("file-1") == record
    assert repository.get_by_id("file-2") is None
