"""Rotina diaria de orfaos do ADR-015 (TASK-ARQ-001), com a regra por finalidade da SPEC-001 (D1).

Os cenarios de vinculo usam a foto da propriedade, que e vinculada a um recurso; a
biblioteca (`general`) tem regra propria, coberta no fim do arquivo.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from storage_fakes import InMemoryObjectStorage
from storage_fakes import file_record as _file_record

from files_api.application.file_link_service import FileLinkService
from files_api.application.orphan_cleanup import OrphanFileCleanup, OrphanRemovalFailure
from files_api.domain.file import FileLink, FilePurpose, FileStatus
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 12, 3, 0, tzinfo=UTC)


def file_record(*args, purpose: FilePurpose = FilePurpose.PROPERTY_PHOTO, **kwargs):
    return _file_record(*args, purpose=purpose, **kwargs)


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


@pytest.mark.parametrize("purpose", [FilePurpose.PROFILE_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_FotoDePerfilEAnexoDoChatSemVinculoSaoRemovidos(purpose: FilePurpose) -> None:
    _, _, cleanup = _setup(file_record(purpose=purpose, created_at=_ago(hours=25)))

    assert cleanup.run().removed == ("file-1",)


def test_BibliotecaLiberadaSemVinculoPermanece() -> None:
    # SPEC-001, D1: o arquivo da biblioteca nunca e vinculado e sai da rotina de orfaos.
    repository, storage, cleanup = _setup(
        file_record(purpose=FilePurpose.GENERAL, status=FileStatus.RELEASED, created_at=_ago(days=30))
    )

    assert cleanup.run().removed == ()
    assert "file-1" in storage.objects
    assert repository.get_by_id("file-1").status is FileStatus.RELEASED


def test_BibliotecaAguardandoVarreduraPermanece() -> None:
    # O conteudo chegou e a varredura foi pedida: quem decide o destino e a varredura.
    record = replace(
        file_record(purpose=FilePurpose.GENERAL, created_at=_ago(days=2)),
        scan_requested_at=_ago(days=2),
    )
    _, _, cleanup = _setup(record)

    assert cleanup.run().removed == ()


def test_BibliotecaSemConteudoHaMaisDe24HorasERemovida() -> None:
    # Conteudo nunca recebido: registro em quarentena sem verificacao pedida.
    repository, _, cleanup = _setup(
        file_record(purpose=FilePurpose.GENERAL, created_at=_ago(hours=25))
    )

    assert cleanup.run().removed == ("file-1",)
    assert repository.get_by_id("file-1").status is FileStatus.REMOVED


def test_BibliotecaSemConteudoHaMenosDe24HorasPermanece() -> None:
    _, _, cleanup = _setup(file_record(purpose=FilePurpose.GENERAL, created_at=_ago(hours=23)))

    assert cleanup.run().removed == ()
