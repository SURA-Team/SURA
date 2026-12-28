"""Leitura e envio de arquivos de pasta (SPEC-002 US1; T037; ADR-054, itens 6 e 9).

Cobre US1-c4 (sem acesso, o arquivo nao aparece e a abertura e negada), US1-c5 (o
envio pede as duas camadas), US1-c6 (arquivo vinculado nao fica em pasta), US1-c7
(destino do envio) e US1-c8 ("Arquivos fora de pastas").
"""

from __future__ import annotations

import pytest
from folder_harness import (
    AUDITOR,
    CID,
    FIN_MANAGER,
    FolderHarness,
    NoUploaderNames,
    principal,
    role,
)
from storage_fakes import RecordingReadSigner

from files_api.application.errors import (
    AccessSourceUnavailableError,
    FolderAccessDeniedError,
    FolderNotFoundError,
    InvalidFileInputError,
    PermissionDeniedError,
)
from files_api.application.file_query_service import FileQueryService
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.application.file_search_service import FileSearchCriteria
from files_api.application.file_service import FileService
from files_api.application.file_uploader_options import FileUploaderOptions
from files_api.domain.file import FileContentType, FilePurpose, NewFile
from files_api.domain.permissions import FILES_READ


class _UploadSigner:
    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int):
        from files_api.application.ports.upload_url_signer import SignedUrl

        return SignedUrl(url=f"https://s3/{storage_key}", expires_at=None)


@pytest.fixture
def h() -> FolderHarness:
    return FolderHarness()


@pytest.fixture
def folder_id(h: FolderHarness) -> str:
    return h.create_folder().folder.folder_id


def _ids(h: FolderHarness, user: str, **criteria) -> list[str]:
    result = h.search.search(principal(user), FileSearchCriteria(**criteria), CID)
    return [view.record.file_id for view in result.items]


def test_US1c4_SemAcessoOArquivoNaoApareceENaoAbre(h: FolderHarness, folder_id: str) -> None:
    inside = h.put_file(folder_id, "file-in")
    outside = h.put_file(None, "file-out")

    assert _ids(h, AUDITOR) == [outside.file_id]
    assert sorted(_ids(h, FIN_MANAGER)) == sorted([inside.file_id, outside.file_id])
    with pytest.raises(FolderAccessDeniedError) as denied:
        h.query.get(principal(AUDITOR), inside.file_id, CID)
    assert denied.value.reason == "folderAccess"
    preview = FileReadUrlService(h.folders.files, RecordingReadSigner(h.now), h.access)
    with pytest.raises(FolderAccessDeniedError):
        preview.issue_preview(principal(AUDITOR), inside.file_id, CID)


def test_ComAConcessaoOArquivoAparece(h: FolderHarness, folder_id: str) -> None:
    inside = h.put_file(folder_id, "file-in")
    h.grants.create_folder_grant(principal(FIN_MANAGER), folder_id, role("auditoria"), CID)

    assert _ids(h, AUDITOR) == [inside.file_id]
    assert h.query.get(principal(AUDITOR), inside.file_id, CID).record.folder_id == folder_id


def test_US1c8_ArquivosForaDePastasSemConsultarAsFontes(h: FolderHarness, folder_id: str) -> None:
    h.put_file(folder_id, "file-in")
    outside = h.put_file(None, "file-out")
    h.users.calls.clear()
    h.organization.calls.clear()
    h.users.down = h.organization.down = True

    assert _ids(h, AUDITOR, without_folder=True) == [outside.file_id]
    assert h.users.calls == h.organization.calls == []


def test_BuscaNaPasta(h: FolderHarness, folder_id: str) -> None:
    inside = h.put_file(folder_id, "file-in")
    h.put_file(None, "file-out")

    assert _ids(h, FIN_MANAGER, folder_id=folder_id) == [inside.file_id]
    with pytest.raises(FolderAccessDeniedError):
        _ids(h, AUDITOR, folder_id=folder_id)
    with pytest.raises(FolderNotFoundError):
        _ids(h, FIN_MANAGER, folder_id="folder-x")


def test_FonteForaSoEscondeOQueDependiaDela(h: FolderHarness, folder_id: str) -> None:
    h.put_file(folder_id, "file-in")
    outside = h.put_file(None, "file-out")
    h.organization.down = True

    # Na lista, some so o arquivo da pasta; na abertura direta, 503.
    assert _ids(h, FIN_MANAGER) == [outside.file_id]
    with pytest.raises(AccessSourceUnavailableError):
        h.query.get(principal(FIN_MANAGER), "file-in", CID)


def test_US1c6_ArquivoVinculadoSegueAAutorizacaoDoDono(h: FolderHarness) -> None:
    photo = h.put_file(None, "photo", purpose=FilePurpose.PROPERTY_PHOTO)

    assert photo.folder_id is None
    # A foto e de quem enviou, fora de qualquer pasta (SPEC-001, D2).
    assert h.query.get(principal(FIN_MANAGER), photo.file_id, CID).record.file_id == "photo"


def test_SemServicoDePastaOArquivoDePastaENegado(h: FolderHarness, folder_id: str) -> None:
    inside = h.put_file(folder_id, "file-in")

    with pytest.raises(FolderAccessDeniedError):
        FileQueryService(h.folders.files, NoUploaderNames()).get(
            principal(FIN_MANAGER), inside.file_id, CID
        )


# --- Lote de URLs e quem enviou (T040 e T042; ADR-054, item 9) ---


def _batch(h: FolderHarness, user: str, *file_ids: str, access=True) -> list[str]:
    service = FileReadUrlService(
        h.folders.files, RecordingReadSigner(h.now), h.access if access else None
    )
    return [item.file_id for item in service.issue_batch(principal(user), file_ids, CID)]


def _uploaders(h: FolderHarness, user: str) -> list[str]:
    options = FileUploaderOptions(h.folders.files, NoUploaderNames(), h.access)
    return [item.user_id for item in options.find_page(principal(user), 1, 20, CID).items]


def test_LoteDeUrlsSoTrazOArquivoDePastaDeQuemAcessa(h: FolderHarness, folder_id: str) -> None:
    h.put_file(folder_id, "file-in")
    h.put_file(None, "file-out")

    assert _batch(h, AUDITOR, "file-in", "file-out") == ["file-out"]
    assert _batch(h, FIN_MANAGER, "file-in", "file-out") == ["file-in", "file-out"]

    h.grants.create_folder_grant(principal(FIN_MANAGER), folder_id, role("auditoria"), CID)

    assert _batch(h, AUDITOR, "file-in", "file-out") == ["file-in", "file-out"]


def test_LoteDeUrlsSemServicoDePastaOuComFonteForaNaoTrazOArquivoDePasta(
    h: FolderHarness, folder_id: str
) -> None:
    h.put_file(folder_id, "file-in")
    h.put_file(None, "file-out")

    assert _batch(h, FIN_MANAGER, "file-in", "file-out", access=False) == ["file-out"]
    h.organization.down = True
    assert _batch(h, FIN_MANAGER, "file-in", "file-out") == ["file-out"]


def test_QuemEnviouSoAparecePorArquivoVisivel(h: FolderHarness, folder_id: str) -> None:
    h.put_file(folder_id, "file-in")

    assert _uploaders(h, AUDITOR) == []
    assert _uploaders(h, FIN_MANAGER) == [FIN_MANAGER]

    h.put_file(None, "file-out")

    assert _uploaders(h, AUDITOR) == [FIN_MANAGER]


# --- Envio (US1-c5, US1-c7) ---


def _service(h: FolderHarness) -> FileService:
    return FileService(
        h.folders.files,
        _UploadSigner(),
        clock=lambda: h.now,
        folder_access=h.access,
    )


def _new(folder_id: str | None, purpose: FilePurpose = FilePurpose.GENERAL) -> NewFile:
    return NewFile(
        content_type=FileContentType.JPEG,
        size_bytes=1000,
        purpose=purpose,
        name="foto",
        folder_id=folder_id,
    )


def test_US1c7_EnvioNaPastaGravaNelaENaRaizFicaFora(h: FolderHarness, folder_id: str) -> None:
    in_folder = _service(h).create(principal(FIN_MANAGER), _new(folder_id), CID)
    at_root = _service(h).create(principal(FIN_MANAGER), _new(None), CID)

    assert h.folders.files.get_by_id(in_folder.record.file_id).folder_id == folder_id
    assert h.folders.files.get_by_id(at_root.record.file_id).folder_id is None


def test_US1c5_EnvioPedeAcessoEPermissao(h: FolderHarness, folder_id: str) -> None:
    h.grants.create_folder_grant(principal(FIN_MANAGER), folder_id, role("auditoria"), CID)

    with pytest.raises(PermissionDeniedError):
        _service(h).create(principal(AUDITOR, FILES_READ), _new(folder_id), CID)
    with pytest.raises(FolderAccessDeniedError):
        _service(h).create(principal("user-sem-acesso"), _new(folder_id), CID)
    assert _service(h).create(principal(AUDITOR), _new(folder_id), CID)


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.PROFILE_PHOTO])
def test_SoABibliotecaVaiParaPasta(h: FolderHarness, folder_id: str, purpose) -> None:
    with pytest.raises(InvalidFileInputError) as invalid:
        _service(h).create(principal(FIN_MANAGER), _new(folder_id, purpose), CID)

    assert invalid.value.field == "folderId"


def test_PastaExcluidaNaoRecebeArquivo(h: FolderHarness, folder_id: str) -> None:
    h.folder_service.delete(principal(FIN_MANAGER), folder_id, CID)

    with pytest.raises(InvalidFileInputError) as invalid:
        _service(h).create(principal(FIN_MANAGER), _new(folder_id), CID)

    assert invalid.value.field == "folderId"
