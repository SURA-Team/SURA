"""Contrato HTTP do `getFile` e criterios de detalhe da TASK-ARQ-003."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from files_contract_support import (
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    SCOPED_READER_TOKEN,
    UNAVAILABLE_TOKEN,
    UPLOADER_ID,
    UPLOADER_TOKEN,
    ContractContext,
    omit,
)

from files_api.api.presenters import format_utc
from files_api.domain.file import FileStatus

FILE_FIELDS = {"id", "name", "contentType", "purpose", "status", "uploadedById", "uploadedAt"}


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def _create_with_status(api: ContractContext, status: FileStatus) -> str:
    file_id = api.create().json()["data"]["fileId"]
    # A transicao e da quarentena (TASK-ARQ-002); aqui o registro e preparado direto.
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))
    return file_id


def test_DetalheDevolveOsDadosInformadosOResponsavelEADataDeEnvio(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    record = api.repository.get_by_id(file_id)

    response = api.get_file(file_id)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"] == {
        "id": file_id,
        "name": "Fachada da unidade Curitiba.jpg",
        "contentType": "image/jpeg",
        "purpose": "general",
        "status": "quarantined",
        "uploadedById": UPLOADER_ID,
        "uploadedAt": format_utc(record.uploaded_at),
    }
    assert body["data"]["uploadedAt"].endswith("Z")


def test_ResponsavelEOUsuarioDoTokenEnaoQuemConsulta(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    # Quem consulta e o leitor; o responsavel continua sendo quem enviou.
    data = api.get_file(file_id).json()["data"]

    assert data["uploadedById"] == UPLOADER_ID


def test_NomeFicaAusenteQuandoNaoInformado(api: ContractContext) -> None:
    file_id = api.create(name=omit()).json()["data"]["fileId"]

    data = api.get_file(file_id).json()["data"]

    assert data.keys() == FILE_FIELDS - {"name"}


@pytest.mark.parametrize(
    "status",
    [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED],
)
def test_DetalheInformaASituacaoEmQualquerUmaDelas(
    api: ContractContext, status: FileStatus
) -> None:
    file_id = _create_with_status(api, status)

    response = api.get_file(file_id)

    assert response.status_code == 200
    assert response.json()["data"]["status"] == status.value


def test_DetalheNaoEntregaConteudoNemUrl(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.RELEASED)

    data = api.get_file(file_id).json()["data"]

    assert data.keys() == FILE_FIELDS


def _create_profile_photo(api: ContractContext, status: FileStatus) -> str:
    file_id = api.create(purpose="profilePhoto").json()["data"]["fileId"]
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))
    return file_id


def test_FotoDePerfilTemDetalheParaQuemEnviou(api: ContractContext) -> None:
    file_id = _create_profile_photo(api, FileStatus.RELEASED)

    response = api.get_file(file_id, token=UPLOADER_TOKEN)

    assert response.status_code == 200
    assert response.json()["data"]["purpose"] == "profilePhoto"
    assert response.json()["data"]["uploadedById"] == UPLOADER_ID


@pytest.mark.parametrize(
    "status",
    [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED],
)
def test_FotoDePerfilDeOutraPessoaRetorna403(api: ContractContext, status: FileStatus) -> None:
    # Foto de perfil e dado pessoal: com files.files.read, so quem enviou a visualiza.
    file_id = _create_profile_photo(api, status)

    response = api.get_file(file_id)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.read"},
    }


def test_ArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.get_file("file-inexistente")

    assert response.status_code == 404
    assert _error(response) == {
        "code": "FILE_NOT_FOUND",
        "message": "Arquivo não encontrado.",
        "details": {},
    }


@pytest.mark.parametrize("token", [CREATE_ONLY_TOKEN, SCOPED_READER_TOKEN])
def test_SemFilesReadIrrestritaRetorna403(api: ContractContext, token: str) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.get_file(file_id, token=token)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.read"},
    }


def test_SemPermissaoNaoRevelaSeOArquivoExiste(api: ContractContext) -> None:
    response = api.get_file("file-inexistente", token=CREATE_ONLY_TOKEN)

    assert response.status_code == 403


def test_IdentificadorLongoDemaisRetorna400(api: ContractContext) -> None:
    response = api.get_file("f" * 65)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "fileId"}


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    response = api.get_file("file-1", token=token)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_SenhaTemporariaRetorna403(api: ContractContext) -> None:
    response = api.get_file("file-1", token=PASSWORD_CHANGE_TOKEN)

    assert response.status_code == 403
    assert _error(response)["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"


def test_AuthIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.get_file("file-1", token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503
