"""Caso de uso de criacao do registro do arquivo (TASK-ARQ-001)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import pytest

from files_api.application.errors import InvalidFileInputError, PermissionDeniedError
from files_api.application.file_service import FileService
from files_api.application.ports.permission_resolver import AccessTokenRejectedError
from files_api.application.ports.upload_url_signer import SignedUrl
from files_api.domain.file import FileContentType, FilePurpose, FileStatus, NewFile
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.domain.upload_policy import UploadPolicy
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 10, 12, 0, tzinfo=UTC)


@dataclass
class RecordingSigner:
    calls: list[tuple[str, str, int]] = field(default_factory=list)
    fail: bool = False

    def sign_upload(self, storage_key: str, content_type: str, size_bytes: int) -> SignedUrl:
        self.calls.append((storage_key, content_type, size_bytes))
        if self.fail:
            raise RuntimeError("assinatura indisponivel")
        return SignedUrl(url=f"https://s3/{storage_key}", expires_at=NOW + timedelta(minutes=10))


def _service(
    repository: InMemoryFileRepository,
    signer: RecordingSigner,
) -> FileService:
    return FileService(
        repository=repository,
        upload_url_signer=signer,
        file_id_factory=lambda: "file-1",
        clock=lambda: NOW,
    )


def _principal(user_id: str | None = "user-1", *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes or (FILES_CREATE,)),
    )


HEIC = NewFile(
    content_type=FileContentType.HEIC,
    size_bytes=3_000_000,
    purpose=FilePurpose.PROFILE_PHOTO,
    name="foto.heic",
)


def test_CriaRegistroEmQuarentenaEAssinaComTipoETamanhoDeclarados() -> None:
    repository = InMemoryFileRepository()
    signer = RecordingSigner()

    view = _service(repository, signer).create(_principal(), HEIC)

    assert signer.calls == [("file-1", "image/heic", 3_000_000)]
    assert view.upload_url.url == "https://s3/file-1"
    assert view.record == repository.get_by_id("file-1")
    assert view.record.status is FileStatus.QUARANTINED
    assert view.record.uploaded_by_id == "user-1"
    assert view.record.uploaded_at == NOW
    assert view.record.storage_key == "file-1"
    assert view.record.purpose is FilePurpose.PROFILE_PHOTO
    assert view.record.name == "foto.heic"


def test_SemPermissaoDeCriacaoRecusaSemAssinarNemGravar() -> None:
    repository = InMemoryFileRepository()
    signer = RecordingSigner()

    with pytest.raises(PermissionDeniedError) as error:
        _service(repository, signer).create(_principal("user-1", FILES_READ), HEIC)

    assert error.value.required_permission == FILES_CREATE
    assert signer.calls == []
    assert repository.get_by_id("file-1") is None


def test_PermissaoCondicionalNaoAutoriza() -> None:
    principal = Principal(
        user_id="user-1",
        permissions=(GrantedPermission(FILES_CREATE, scope="self"),),
    )

    with pytest.raises(PermissionDeniedError):
        _service(InMemoryFileRepository(), RecordingSigner()).create(principal, HEIC)


def test_TokenSemResponsavelERecusado() -> None:
    repository = InMemoryFileRepository()

    with pytest.raises(AccessTokenRejectedError):
        _service(repository, RecordingSigner()).create(_principal(None), HEIC)

    assert repository.get_by_id("file-1") is None


def test_FalhaNaAssinaturaNaoDeixaRegistroGravado() -> None:
    repository = InMemoryFileRepository()

    with pytest.raises(RuntimeError):
        _service(repository, RecordingSigner(fail=True)).create(_principal(), HEIC)

    assert repository.get_by_id("file-1") is None


# SPEC-001: politica e permissao por finalidade (T035; FR-005 e FR-013).


def _policy_service(repository: InMemoryFileRepository, scan: bool = True) -> FileService:
    return FileService(
        repository=repository,
        upload_url_signer=RecordingSigner(),
        file_id_factory=lambda: "file-1",
        clock=lambda: NOW,
        policy=UploadPolicy(scan_configured=scan),
    )


def test_AnexoDoChatExigeAPermissaoDoAnexo() -> None:
    repository = InMemoryFileRepository()
    data = NewFile(FileContentType.PDF, 1_000, FilePurpose.CHAT_ATTACHMENT)

    with pytest.raises(PermissionDeniedError) as error:
        _policy_service(repository).create(_principal("user-1", FILES_CREATE), data)

    assert error.value.required_permission == FILES_CHAT_ATTACHMENTS_CREATE
    assert repository.get_by_id("file-1") is None
    view = _policy_service(repository).create(
        _principal("user-1", FILES_CHAT_ATTACHMENTS_CREATE), data
    )
    assert view.record.purpose is FilePurpose.CHAT_ATTACHMENT


@pytest.mark.parametrize(
    "purpose", [FilePurpose.GENERAL, FilePurpose.PROFILE_PHOTO, FilePurpose.PROPERTY_PHOTO]
)
def test_PermissaoDoAnexoNaoCriaAsDemaisFinalidades(purpose: FilePurpose) -> None:
    data = NewFile(FileContentType.JPEG, 1_000, purpose, name="foto")

    with pytest.raises(PermissionDeniedError) as error:
        _policy_service(InMemoryFileRepository()).create(
            _principal("user-1", FILES_CHAT_ATTACHMENTS_CREATE), data
        )

    assert error.value.required_permission == FILES_CREATE


@pytest.mark.parametrize(
    ("data", "field"),
    [
        (NewFile(FileContentType.PDF, 1_000, FilePurpose.PROPERTY_PHOTO), "contentType"),
        (NewFile(FileContentType.PDF, 26_214_401, FilePurpose.GENERAL, name="a"), "sizeBytes"),
        (NewFile(FileContentType.PDF, 1_000, FilePurpose.GENERAL), "name"),
    ],
)
def test_PoliticaRecusaOCampoSemGravarNemAssinar(data: NewFile, field: str) -> None:
    repository = InMemoryFileRepository()

    with pytest.raises(InvalidFileInputError) as error:
        _policy_service(repository).create(_principal(), data)

    assert error.value.field == field
    assert repository.get_by_id("file-1") is None


def test_SemVarreduraDocumentoERecusadoPeloTipo() -> None:
    data = NewFile(FileContentType.PDF, 1_000, FilePurpose.GENERAL, name="relatorio.pdf")

    with pytest.raises(InvalidFileInputError) as error:
        _policy_service(InMemoryFileRepository(), scan=False).create(_principal(), data)

    assert error.value.field == "contentType"


def test_PermissaoEConferidaAntesDaPolitica() -> None:
    # Quem nao pode criar recebe 403, e nao o motivo da recusa do arquivo.
    data = NewFile(FileContentType.PDF, 1_000, FilePurpose.PROPERTY_PHOTO)

    with pytest.raises(PermissionDeniedError):
        _policy_service(InMemoryFileRepository()).create(_principal("user-1", FILES_READ), data)
