"""Rotina diaria de orfaos do ADR-015 (TASK-ARQ-001)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from storage_fakes import InMemoryObjectStorage, file_record

from files_api.application.file_link_service import FileLinkService
from files_api.application.orphan_cleanup import OrphanFileCleanup, OrphanRemovalFailure
from files_api.domain.file import FileLink, FileStatus
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 12, 3, 0, tzinfo=UTC)


def _ago(**delta: float) -> datetime:
    return NOW - timedelta(**delta)


def _setup(*records):
    repository = InMemoryFileRepository(list(records))
    storage = InMemoryObjectStorage(
        objects={record.storage_key: (b"conteudo", "image/jpeg") for record in records}
    )
    cleanup = OrphanFileCleanup(repository, storage, clock=lambda: NOW)
    return repository, storage, cleanup


def test_SemVinculoHaMaisDe24HorasERemovido() -> None:
    repository, storage, cleanup = _setup(file_record(created_at=_ago(hours=25)))

    report = cleanup.run()

    assert report.removed == ("file-1",)
    assert report.failures == ()
    assert "file-1" not in storage.objects
    record = repository.get_by_id("file-1")
    assert record.status is FileStatus.REMOVED
    assert record.updated_at == NOW


def test_VinculadoNaoERemovido() -> None:
    repository, storage, cleanup = _setup(file_record(created_at=_ago(days=10)))
    repository.add_link(FileLink("file-1", "property", "prop-1", _ago(days=9)))

    report = cleanup.run()

    assert report.removed == ()
    assert "file-1" in storage.objects
    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED


def test_SemVinculoHaMenosDe24HorasPermanece() -> None:
    _, storage, cleanup = _setup(file_record(created_at=_ago(hours=23, minutes=59)))

    assert cleanup.run().removed == ()
    assert "file-1" in storage.objects


def test_Exatamente24HorasAindaPermanece() -> None:
    # O ADR-015 remove o que ficou sem vinculo por mais de 24 horas.
    _, storage, cleanup = _setup(file_record(created_at=_ago(hours=24)))

    assert cleanup.run().removed == ()
    assert "file-1" in storage.objects


def test_DesvinculadoHaMenosDe24HorasPermanece() -> None:
    repository, storage, cleanup = _setup(file_record(created_at=_ago(days=5)))
    links = FileLinkService(repository, clock=lambda: _ago(days=4))
    links.link("file-1", "property", "prop-1")
    FileLinkService(repository, clock=lambda: _ago(hours=2)).unlink("file-1", "property", "prop-1")

    assert cleanup.run().removed == ()
    assert "file-1" in storage.objects


def test_LiberadoSemVinculoTambemERemovido() -> None:
    repository, _, cleanup = _setup(
        file_record(status=FileStatus.RELEASED, created_at=_ago(hours=30))
    )

    assert cleanup.run().removed == ("file-1",)
    assert repository.get_by_id("file-1").status is FileStatus.REMOVED


def test_JaRemovidoNaoEProcessadoDeNovo() -> None:
    _, storage, cleanup = _setup(file_record(status=FileStatus.REMOVED, created_at=_ago(days=3)))

    assert cleanup.run().removed == ()
    assert storage.deleted == []


def test_FalhaEmUmArquivoNaoInterrompeOsDemais() -> None:
    repository, storage, cleanup = _setup(
        file_record("file-1", created_at=_ago(days=2)),
        file_record("file-2", created_at=_ago(days=2)),
    )
    storage.fail_on_delete.add("file-1")

    report = cleanup.run()

    assert report.removed == ("file-2",)
    assert report.failures == (OrphanRemovalFailure("file-1", "ConnectionError"),)
    # O registro so muda depois de o conteudo sair do armazenamento.
    assert repository.get_by_id("file-1").status is FileStatus.QUARANTINED
    assert "file-1" in storage.objects


def test_VinculoQueChegaDuranteARotinaSalvaOArquivo() -> None:
    class LinkArrivesDuringRun(InMemoryFileRepository):
        def list_orphans(self, unlinked_before):
            orphans = super().list_orphans(unlinked_before)
            self.add_link(FileLink("file-1", "property", "prop-1", NOW))
            return orphans

    repository = LinkArrivesDuringRun([file_record(created_at=_ago(days=2))])
    storage = InMemoryObjectStorage(objects={"file-1": (b"conteudo", "image/jpeg")})

    report = OrphanFileCleanup(repository, storage, clock=lambda: NOW).run()

    assert report.removed == ()
    assert "file-1" in storage.objects
