"""Quem ve cada arquivo, pela tabela do modelo de dados da SPEC-001 (ADR-054, item 6; D2)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from storage_fakes import file_record

from files_api.domain.file import FilePurpose, FileRecord, FileStatus

SENDER = "user-1"  # quem enviou, em `storage_fakes.file_record`
OTHER = "user-2"

RESTRICTED = [FilePurpose.PROFILE_PHOTO, FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT]


def _record(purpose: FilePurpose, status: FileStatus = FileStatus.RELEASED) -> FileRecord:
    return file_record(purpose=purpose, status=status)


# getFile e getFilePreviewUrl


@pytest.mark.parametrize("user_id", [SENDER, OTHER])
def test_BibliotecaEVisivelAQuemTemALeitura(user_id: str) -> None:
    assert _record(FilePurpose.GENERAL).is_visible_to(user_id)


@pytest.mark.parametrize("purpose", RESTRICTED)
def test_FotosEAnexoSoParaQuemEnviou(purpose: FilePurpose) -> None:
    record = _record(purpose)

    assert record.is_visible_to(SENDER)
    assert not record.is_visible_to(OTHER)
    assert not record.is_visible_to(None)


# getFileReadUrls


def test_LoteSoDevolveArquivoLiberado() -> None:
    for status in (FileStatus.QUARANTINED, FileStatus.REMOVED):
        record = _record(FilePurpose.GENERAL, status)
        assert not record.readable_in_batch(SENDER, can_read_library=True, profile_link_active=True)


def test_LoteDaBibliotecaSegueAPermissaoDeLeitura() -> None:
    record = _record(FilePurpose.GENERAL)

    assert record.readable_in_batch(OTHER, can_read_library=True, profile_link_active=False)
    # Nem quem enviou le pela biblioteca sem `files.files.read`.
    assert not record.readable_in_batch(SENDER, can_read_library=False, profile_link_active=False)


def test_FotoDePerfilDeOutraPessoaSoComVinculoVigente() -> None:
    # D2: a foto de perfil de outra pessoa vai a qualquer pessoa autenticada se houver
    # vinculo `userProfile` vigente (revisao de 2026-12-09 do ADR-049, item 3).
    record = _record(FilePurpose.PROFILE_PHOTO)

    assert record.readable_in_batch(OTHER, can_read_library=False, profile_link_active=True)
    assert not record.readable_in_batch(OTHER, can_read_library=True, profile_link_active=False)


def test_FotoDePerfilDeOutraPessoaNaoVaiPeloGetFile() -> None:
    # Fora do lote, a regra continua "so quem enviou".
    assert not _record(FilePurpose.PROFILE_PHOTO).is_visible_to(OTHER)


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_LoteDaFotoDaPropriedadeEDoAnexoSoParaQuemEnviou(purpose: FilePurpose) -> None:
    record = _record(purpose)

    assert record.readable_in_batch(SENDER, can_read_library=False, profile_link_active=False)
    assert not record.readable_in_batch(OTHER, can_read_library=True, profile_link_active=True)


@pytest.mark.parametrize("purpose", RESTRICTED)
def test_QuemEnviouLeNoLoteSemPermissaoDaBiblioteca(purpose: FilePurpose) -> None:
    record = _record(purpose)

    assert record.readable_in_batch(SENDER, can_read_library=False, profile_link_active=False)
    assert not replace(record, uploaded_by_id=OTHER).readable_in_batch(
        SENDER, can_read_library=False, profile_link_active=False
    )
