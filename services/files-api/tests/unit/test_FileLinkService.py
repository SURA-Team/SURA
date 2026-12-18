"""Vinculo do arquivo ao recurso do consumidor (TASK-ARQ-001)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from storage_fakes import file_record

from files_api.application.errors import StoredFileNotFoundError
from files_api.application.file_link_service import FileLinkService
from files_api.domain.file import FileLink, FilePurpose, FileStatus
from files_api.infrastructure.repositories import InMemoryFileRepository

CREATED_AT = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)
NOW = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)


def _service(repository: InMemoryFileRepository) -> FileLinkService:
    return FileLinkService(repository, clock=lambda: NOW)


def test_VincularMarcaOArquivoComoEmUso() -> None:
    # A foto da propriedade e a finalidade vinculada e sujeita a rotina de orfaos (SPEC-001, D1).
    repository = InMemoryFileRepository([file_record(purpose=FilePurpose.PROPERTY_PHOTO)])

    _service(repository).link("file-1", "property", "prop-1")

    assert repository.has_links("file-1")
    assert repository.list_orphans(NOW) == []


def test_VincularDeNovoEIdempotente() -> None:
    repository = InMemoryFileRepository([file_record()])
    service = _service(repository)

    service.link("file-1", "property", "prop-1")
    service.link("file-1", "property", "prop-1")
    service.unlink("file-1", "property", "prop-1")

    assert not repository.has_links("file-1")


def test_ArquivoEmQuarentenaPodeSerVinculado() -> None:
    # A propriedade pode ser salva enquanto a foto ainda esta em verificacao (ADR-023).
    repository = InMemoryFileRepository([file_record(status=FileStatus.QUARANTINED)])

    _service(repository).link("file-1", "property", "prop-1")

    assert repository.has_links("file-1")


@pytest.mark.parametrize("records", [[], [file_record(status=FileStatus.REMOVED)]])
def test_VincularArquivoInexistenteOuRemovidoERecusado(records) -> None:
    repository = InMemoryFileRepository(records)

    with pytest.raises(StoredFileNotFoundError):
        _service(repository).link("file-1", "property", "prop-1")

    assert not repository.has_links("file-1")


def test_DesvincularRecomecaAJanelaDoOrfao() -> None:
    repository = InMemoryFileRepository([file_record(created_at=CREATED_AT)])
    service = _service(repository)
    service.link("file-1", "property", "prop-1")

    service.unlink("file-1", "property", "prop-1")

    record = repository.get_by_id("file-1")
    assert record.unlinked_at == NOW
    assert record.updated_at == NOW
    assert record.uploaded_at == CREATED_AT


def test_DesvincularOQueNaoExisteNaoMudaAJanela() -> None:
    repository = InMemoryFileRepository([file_record(created_at=CREATED_AT)])

    _service(repository).unlink("file-1", "property", "prop-1")

    assert repository.get_by_id("file-1").unlinked_at == CREATED_AT


def test_ComOutroVinculoOArquivoContinuaEmUso() -> None:
    repository = InMemoryFileRepository([file_record()])
    service = _service(repository)
    service.link("file-1", "property", "prop-1")
    service.link("file-1", "userProfile", "user-7")

    service.unlink("file-1", "property", "prop-1")

    assert repository.has_links("file-1")


def test_DesvincularArquivoInexistenteERecusado() -> None:
    with pytest.raises(StoredFileNotFoundError):
        _service(InMemoryFileRepository()).unlink("file-1", "property", "prop-1")


def test_DesvincularNaoDesfazOQueMudouDepoisDaLeitura() -> None:
    # Ponto 2 da revisao: se a rotina de orfaos (ou a conversao) mudar o registro entre
    # a leitura e o desvinculo, a mudanca permanece.
    class RemovedAfterRead(InMemoryFileRepository):
        def get_by_id(self, file_id):
            record = super().get_by_id(file_id)
            if record is not None:
                self.save(replace(record, status=FileStatus.REMOVED))
            return record

    repository = RemovedAfterRead([file_record(status=FileStatus.RELEASED)])
    repository.add_link(FileLink("file-1", "property", "prop-1", CREATED_AT))

    _service(repository).unlink("file-1", "property", "prop-1")

    record = InMemoryFileRepository.get_by_id(repository, "file-1")
    assert record.status is FileStatus.REMOVED
    assert record.unlinked_at == NOW
