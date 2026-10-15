"""URL de leitura de 15 minutos, so para arquivo liberado (TASK-ARQ-001)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from storage_fakes import RecordingReadSigner, file_record

from files_api.application.errors import FileInQuarantineError, StoredFileNotFoundError
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.domain.file import FileStatus
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)


def _service(*records) -> tuple[FileReadUrlService, RecordingReadSigner]:
    signer = RecordingReadSigner(signed_at=NOW)
    service = FileReadUrlService(InMemoryFileRepository(list(records)), signer)
    return service, signer


def test_ArquivoLiberadoRecebeUrlDe15Minutos() -> None:
    service, signer = _service(file_record(status=FileStatus.RELEASED))

    signed = service.issue("file-1")

    assert signer.calls == ["file-1"]
    assert signed.url == "https://s3/file-1?leitura"
    assert signed.expires_at - NOW == timedelta(minutes=15)


def test_ArquivoEmQuarentenaERecusadoSemAssinar() -> None:
    service, signer = _service(file_record(status=FileStatus.QUARANTINED))

    with pytest.raises(FileInQuarantineError):
        service.issue("file-1")

    assert signer.calls == []


@pytest.mark.parametrize("records", [(), (file_record(status=FileStatus.REMOVED),)])
def test_ArquivoInexistenteOuRemovidoERecusado(records) -> None:
    service, signer = _service(*records)

    with pytest.raises(StoredFileNotFoundError):
        service.issue("file-1")

    assert signer.calls == []
