"""URL de leitura de 15 minutos, so para arquivo liberado (TASK-ARQ-001 e TASK-ARQ-003)."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from storage_fakes import RecordingReadSigner, file_record

from files_api.application.errors import (
    FileInQuarantineError,
    PermissionDeniedError,
    StoredFileNotFoundError,
)
from files_api.application.file_read_url_service import FileReadUrlService
from files_api.domain.file import FilePurpose, FileStatus
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

NOW = datetime(2026, 10, 12, 9, 0, tzinfo=UTC)

READER = Principal(user_id="reader-1", permissions=(GrantedPermission(FILES_READ),))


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


def test_PreVisualizacaoComFilesReadRecebeUrlDe15Minutos() -> None:
    service, signer = _service(file_record(status=FileStatus.RELEASED))

    signed = service.issue_preview(READER, "file-1")

    assert signer.calls == ["file-1"]
    assert signed.expires_at - NOW == timedelta(minutes=15)


def test_PreVisualizacaoDeArquivoEmQuarentenaERecusada() -> None:
    service, signer = _service(file_record(status=FileStatus.QUARANTINED))

    with pytest.raises(FileInQuarantineError):
        service.issue_preview(READER, "file-1")

    assert signer.calls == []


@pytest.mark.parametrize(
    "permissions",
    [
        (),
        (GrantedPermission(FILES_CREATE),),
        # Escopo ainda nao e avaliado neste servico: fail closed.
        (GrantedPermission(FILES_READ, scope="self"),),
    ],
)
def test_PreVisualizacaoSemFilesReadIrrestritaERecusadaAntesDaBusca(permissions) -> None:
    # Nem o arquivo inexistente revela isso: a permissao vem antes da busca.
    service, signer = _service()

    with pytest.raises(PermissionDeniedError) as error:
        service.issue_preview(Principal(user_id="user-2", permissions=permissions), "file-1")

    assert error.value.required_permission == FILES_READ
    assert signer.calls == []


def _profile_photo(status: FileStatus = FileStatus.RELEASED):
    # `file_record` cria o arquivo como enviado por "user-1".
    return replace(file_record(status=status), purpose=FilePurpose.PROFILE_PHOTO)


def test_PreVisualizacaoDaFotoDePerfilParaQuemEnviou() -> None:
    service, signer = _service(_profile_photo())
    uploader = Principal(user_id="user-1", permissions=(GrantedPermission(FILES_READ),))

    service.issue_preview(uploader, "file-1")

    assert signer.calls == ["file-1"]


@pytest.mark.parametrize("status", [FileStatus.RELEASED, FileStatus.QUARANTINED])
def test_PreVisualizacaoDaFotoDePerfilDeOutraPessoaERecusadaSemAssinar(
    status: FileStatus,
) -> None:
    # Em quarentena, a recusa e 403, e nao 409: a situacao nao e revelada.
    service, signer = _service(_profile_photo(status))

    with pytest.raises(PermissionDeniedError) as error:
        service.issue_preview(READER, "file-1")

    assert error.value.required_permission == FILES_READ
    assert signer.calls == []


def test_LeituraInternaDaFotoDePerfilNaoVerificaQuemEnviou() -> None:
    # O servico consumidor autoriza o proprio recurso antes de chamar `issue`.
    service, signer = _service(_profile_photo())

    service.issue("file-1")

    assert signer.calls == ["file-1"]


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_PreVisualizacaoDaFotoDaPropriedadeEDoAnexoSoParaQuemEnviou(purpose: FilePurpose) -> None:
    # SPEC-001 (T069): mesma regra da foto de perfil (ADR-054, item 6).
    service, signer = _service(file_record(purpose=purpose, status=FileStatus.RELEASED))
    uploader = Principal(user_id="user-1", permissions=(GrantedPermission(FILES_READ),))

    with pytest.raises(PermissionDeniedError):
        service.issue_preview(READER, "file-1")
    assert signer.calls == []

    service.issue_preview(uploader, "file-1")
    assert signer.calls == ["file-1"]
