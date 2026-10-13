"""Conversao do HEIC recebido, guardando so o JPEG (TASK-ARQ-001)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from image_samples import heic_with_gps, open_image
from storage_fakes import InMemoryObjectStorage, file_record

from files_api.application.errors import (
    FileContentNotReceivedError,
    ImageNotConvertibleError,
    StoredFileNotFoundError,
)
from files_api.application.heic_conversion import HeicConversion
from files_api.domain.file import FileContentType, FileStatus
from files_api.infrastructure.images import PillowJpegConverter
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)


def _setup(record, content: bytes | None):
    repository = InMemoryFileRepository([record])
    storage = InMemoryObjectStorage()
    if content is not None:
        storage.write(record.storage_key, content, record.content_type.value)
    conversion = HeicConversion(repository, storage, PillowJpegConverter(), clock=lambda: NOW)
    return repository, storage, conversion


def test_HeicEArmazenadoComoJpegEOOriginalNaoPermanece() -> None:
    repository, storage, conversion = _setup(
        file_record(content_type=FileContentType.HEIC),
        heic_with_gps(),
    )

    converted = conversion.convert("file-1")

    # Uma unica chave no armazenamento, agora com o JPEG.
    assert list(storage.objects) == ["file-1"]
    content, content_type = storage.objects["file-1"]
    assert content_type == "image/jpeg"
    assert open_image(content).format == "JPEG"
    assert converted.content_type is FileContentType.JPEG
    assert converted.size_bytes == len(content)
    assert converted.updated_at == NOW
    assert repository.get_by_id("file-1") == converted


def test_ConversaoNaoMudaASituacaoDoArquivo() -> None:
    _, _, conversion = _setup(file_record(content_type=FileContentType.HEIC), heic_with_gps())

    assert conversion.convert("file-1").status is FileStatus.QUARANTINED


@pytest.mark.parametrize(
    "content_type",
    [FileContentType.JPEG, FileContentType.PNG, FileContentType.WEBP],
)
def test_OutrosTiposNaoSaoConvertidos(content_type: FileContentType) -> None:
    record = file_record(content_type=content_type)
    _, storage, conversion = _setup(record, b"conteudo original")

    assert conversion.convert("file-1") == record
    assert storage.objects["file-1"] == (b"conteudo original", content_type.value)


def test_HeicAindaNaoEnviadoERecusado() -> None:
    _, _, conversion = _setup(file_record(content_type=FileContentType.HEIC), None)

    with pytest.raises(FileContentNotReceivedError):
        conversion.convert("file-1")


def test_ConteudoInvalidoNaoSubstituiOObjeto() -> None:
    repository, storage, conversion = _setup(
        file_record(content_type=FileContentType.HEIC),
        b"nao e imagem",
    )

    with pytest.raises(ImageNotConvertibleError):
        conversion.convert("file-1")

    assert storage.objects["file-1"] == (b"nao e imagem", "image/heic")
    assert repository.get_by_id("file-1").content_type is FileContentType.HEIC


@pytest.mark.parametrize("status", [None, FileStatus.REMOVED])
def test_ArquivoInexistenteOuRemovidoERecusado(status: FileStatus | None) -> None:
    repository = InMemoryFileRepository()
    if status is not None:
        repository.save(file_record(content_type=FileContentType.HEIC, status=status))
    conversion = HeicConversion(repository, InMemoryObjectStorage(), PillowJpegConverter())

    with pytest.raises(StoredFileNotFoundError):
        conversion.convert("file-1")
