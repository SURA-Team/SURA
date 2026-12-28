"""Politica de envio por finalidade e por ambiente (SPEC-001; ADR-015 e ADR-053, item 2)."""

from __future__ import annotations

import pytest

from files_api.domain.file import (
    MAX_DOCUMENT_SIZE_BYTES,
    MAX_SIZE_BYTES,
    ContentFamily,
    FileContentType,
    FilePurpose,
    NewFile,
)
from files_api.domain.upload_policy import MAX_AUDIO_DURATION_SECONDS, UploadPolicy

WITH_SCAN = UploadPolicy(scan_configured=True)
WITHOUT_SCAN = UploadPolicy(scan_configured=False)

IMAGES = {t for t in FileContentType if t.family is ContentFamily.IMAGE}
DOCUMENTS = {t for t in FileContentType if t.family is ContentFamily.DOCUMENT}


def _types(policy: UploadPolicy, purpose: FilePurpose) -> set[FileContentType]:
    return {limit.content_type for limit in policy.types_for(purpose)}


def test_LimitesSao10MbPara_Imagem_E25MbParaDocumentoEAudio() -> None:
    assert MAX_SIZE_BYTES == 10_485_760
    assert MAX_DOCUMENT_SIZE_BYTES == 26_214_400
    assert MAX_AUDIO_DURATION_SECONDS == 300


def test_FamiliasDosTipos() -> None:
    assert IMAGES == {
        FileContentType.JPEG,
        FileContentType.PNG,
        FileContentType.WEBP,
        FileContentType.HEIC,
    }
    assert DOCUMENTS == {
        FileContentType.PDF,
        FileContentType.DOCX,
        FileContentType.XLSX,
        FileContentType.PPTX,
        FileContentType.TXT,
        FileContentType.CSV,
    }
    assert FileContentType.AUDIO_MP4.family is ContentFamily.AUDIO


def test_ComVarreduraBibliotecaAceitaImagemEDocumento() -> None:
    assert _types(WITH_SCAN, FilePurpose.GENERAL) == IMAGES | DOCUMENTS


def test_ComVarreduraChatAceitaImagemDocumentoEAudio() -> None:
    assert _types(WITH_SCAN, FilePurpose.CHAT_ATTACHMENT) == (
        IMAGES | DOCUMENTS | {FileContentType.AUDIO_MP4}
    )


@pytest.mark.parametrize("purpose", [FilePurpose.PROFILE_PHOTO, FilePurpose.PROPERTY_PHOTO])
@pytest.mark.parametrize("policy", [WITH_SCAN, WITHOUT_SCAN], ids=["com", "sem"])
def test_FotosSoAceitamImagem(policy: UploadPolicy, purpose: FilePurpose) -> None:
    assert _types(policy, purpose) == IMAGES


@pytest.mark.parametrize("purpose", list(FilePurpose))
def test_SemVarreduraNenhumaFinalidadeAceitaDocumentoOuAudio(purpose: FilePurpose) -> None:
    # ADR-053, item 2: documento e audio so onde ha varredura configurada.
    assert _types(WITHOUT_SCAN, purpose) == IMAGES


def test_AudioSoNoChatETemDuracaoMaxima() -> None:
    for purpose in FilePurpose:
        limit = WITH_SCAN.limit_for(purpose, FileContentType.AUDIO_MP4)
        if purpose is FilePurpose.CHAT_ATTACHMENT:
            assert limit is not None
            assert limit.max_size_bytes == MAX_DOCUMENT_SIZE_BYTES
            assert limit.max_duration_seconds == 300
        else:
            assert limit is None


def test_ImagemEDocumentoNaoTemDuracao() -> None:
    for limit in WITH_SCAN.types_for(FilePurpose.GENERAL):
        assert limit.max_duration_seconds is None
        expected = MAX_SIZE_BYTES if limit.content_type in IMAGES else MAX_DOCUMENT_SIZE_BYTES
        assert limit.max_size_bytes == expected


def _new(content_type: FileContentType, size: int, purpose: FilePurpose, name: str | None = "a"):
    return NewFile(content_type=content_type, size_bytes=size, purpose=purpose, name=name)


@pytest.mark.parametrize(
    ("data", "field"),
    [
        (_new(FileContentType.PDF, 1, FilePurpose.PROPERTY_PHOTO), "contentType"),
        (_new(FileContentType.AUDIO_MP4, 1, FilePurpose.GENERAL), "contentType"),
        (_new(FileContentType.JPEG, MAX_SIZE_BYTES + 1, FilePurpose.GENERAL), "sizeBytes"),
        (_new(FileContentType.PDF, MAX_DOCUMENT_SIZE_BYTES + 1, FilePurpose.GENERAL), "sizeBytes"),
        (_new(FileContentType.PDF, 1, FilePurpose.GENERAL, name=None), "name"),
        # O tipo vem antes do tamanho e do nome (tabela de validacoes do contrato).
        (_new(FileContentType.PDF, MAX_DOCUMENT_SIZE_BYTES + 1, FilePurpose.PROFILE_PHOTO, None), "contentType"),
    ],
)
def test_CampoRecusadoPelaPolitica(data: NewFile, field: str) -> None:
    assert WITH_SCAN.rejected_field(data) == field


@pytest.mark.parametrize(
    "data",
    [
        _new(FileContentType.JPEG, MAX_SIZE_BYTES, FilePurpose.GENERAL),
        _new(FileContentType.PDF, MAX_DOCUMENT_SIZE_BYTES, FilePurpose.GENERAL),
        _new(FileContentType.AUDIO_MP4, MAX_DOCUMENT_SIZE_BYTES, FilePurpose.CHAT_ATTACHMENT, None),
        _new(FileContentType.PNG, 1, FilePurpose.PROPERTY_PHOTO, None),
        _new(FileContentType.HEIC, 1, FilePurpose.PROFILE_PHOTO, None),
    ],
)
def test_EnvioDentroDaPoliticaEAceito(data: NewFile) -> None:
    assert WITH_SCAN.rejected_field(data) is None


def test_SemVarreduraDocumentoNaBibliotecaERecusadoPeloTipo() -> None:
    data = _new(FileContentType.PDF, 1, FilePurpose.GENERAL)

    assert WITHOUT_SCAN.rejected_field(data) == "contentType"
