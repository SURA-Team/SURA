"""Consulta do detalhe do arquivo (TASK-ARQ-003)."""

from __future__ import annotations

from dataclasses import replace

import pytest
from storage_fakes import file_record

from files_api.application.errors import PermissionDeniedError, StoredFileNotFoundError
from files_api.application.file_query_service import FileQueryService
from files_api.domain.file import FilePurpose, FileStatus
from files_api.domain.permissions import (
    FILES_CREATE,
    FILES_READ,
    GrantedPermission,
    Principal,
)
from files_api.infrastructure.repositories import InMemoryFileRepository

READER = Principal(user_id="reader-1", permissions=(GrantedPermission(FILES_READ),))


def _service(*records) -> FileQueryService:
    return FileQueryService(InMemoryFileRepository(list(records)))


@pytest.mark.parametrize(
    "status",
    [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED],
)
def test_DetalheEAtendidoEmQualquerSituacao(status: FileStatus) -> None:
    record = file_record(status=status)

    assert _service(record).get(READER, "file-1") == record


def test_ArquivoInexistenteERecusado() -> None:
    with pytest.raises(StoredFileNotFoundError):
        _service().get(READER, "file-1")


@pytest.mark.parametrize(
    "permissions",
    [
        (),
        (GrantedPermission(FILES_CREATE),),
        (GrantedPermission(FILES_READ, scope="self"),),
    ],
)
def test_SemFilesReadIrrestritaERecusado(permissions) -> None:
    service = _service(file_record())

    with pytest.raises(PermissionDeniedError) as error:
        service.get(Principal(user_id="user-2", permissions=permissions), "file-1")

    assert error.value.required_permission == FILES_READ


def _profile_photo(status: FileStatus = FileStatus.RELEASED):
    # `file_record` cria o arquivo como enviado por "user-1".
    return replace(file_record(status=status), purpose=FilePurpose.PROFILE_PHOTO)


def test_FotoDePerfilEAtendidaParaQuemEnviou() -> None:
    record = _profile_photo()
    uploader = Principal(user_id="user-1", permissions=(GrantedPermission(FILES_READ),))

    assert _service(record).get(uploader, "file-1") == record


@pytest.mark.parametrize(
    "status",
    [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED],
)
def test_FotoDePerfilDeOutraPessoaERecusada(status: FileStatus) -> None:
    with pytest.raises(PermissionDeniedError) as error:
        _service(_profile_photo(status)).get(READER, "file-1")

    assert error.value.required_permission == FILES_READ


def test_FotoDePerfilSemUsuarioIdentificadoERecusada() -> None:
    anonymous = Principal(user_id=None, permissions=(GrantedPermission(FILES_READ),))

    with pytest.raises(PermissionDeniedError):
        _service(_profile_photo()).get(anonymous, "file-1")
