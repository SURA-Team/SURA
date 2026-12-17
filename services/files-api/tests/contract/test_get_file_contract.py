"""Contrato HTTP do `getFile` e criterios de detalhe da TASK-ARQ-003."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from files_contract_support import (
    CHAT_TOKEN,
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    OTHER_UPLOADER_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    SCOPED_READER_TOKEN,
    UNAVAILABLE_TOKEN,
    UPLOADER_ID,
    UPLOADER_TOKEN,
    ContractContext,
    omit,
)

from files_api.api.presenters import format_utc
from files_api.domain.file import FileStatus, RejectionReason

FILE_FIELDS = {"id", "name", "contentType", "purpose", "status", "uploadedById", "uploadedAt", "sizeBytes"}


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
        "sizeBytes": record.size_bytes,
    }
    assert body["data"]["uploadedAt"].endswith("Z")


def test_ResponsavelEOUsuarioDoTokenEnaoQuemConsulta(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    # Quem consulta e o leitor; o responsavel continua sendo quem enviou.
    data = api.get_file(file_id).json()["data"]

    assert data["uploadedById"] == UPLOADER_ID


def test_NomeFicaAusenteQuandoNaoInformado(api: ContractContext) -> None:
    # Na biblioteca o nome e obrigatorio (SPEC-001, T4); fora dela continua opcional.
    file_id = api.create(name=omit(), purpose="profilePhoto").json()["data"]["fileId"]

    data = api.get_file(file_id, token=UPLOADER_TOKEN).json()["data"]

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


# SPEC-001 (T050): o motivo da recusa fica so no registro interno (FR-012, DEC-065 q2).


def test_DocumentoRecusadoNaVerificacaoMostraSoASituacao(api: ContractContext) -> None:
    api.policy.scan_configured = True
    file_id = api.create(
        contentType="application/pdf", sizeBytes=1000, name="relatorio.pdf"
    ).json()["data"]["fileId"]
    api.repository.save(
        api.repository.get_by_id(file_id).removed(datetime(2026, 10, 6, tzinfo=UTC))
    )

    response = api.get_file(file_id)

    assert response.status_code == 200
    body = response.text
    assert response.json()["data"]["status"] == "removed"
    assert response.json()["data"].keys() == FILE_FIELDS
    for reason in RejectionReason:
        assert reason.value not in body


@pytest.mark.parametrize("purpose", ["propertyPhoto", "chatAttachment"])
def test_FotoDaPropriedadeEAnexoDeOutraPessoaRetornam403(
    api: ContractContext, purpose: str
) -> None:
    # ADR-054, item 6: fora da biblioteca, so quem enviou visualiza.
    token = CHAT_TOKEN if purpose == "chatAttachment" else UPLOADER_TOKEN
    file_id = api.create(token=token, purpose=purpose).json()["data"]["fileId"]

    assert api.get_file(file_id, token=OTHER_UPLOADER_TOKEN).status_code == 403


@pytest.mark.parametrize(
    ("purpose", "token"),
    [
        ("profilePhoto", UPLOADER_TOKEN),
        ("propertyPhoto", UPLOADER_TOKEN),
    ],
)
def test_FotoTemDetalheParaQuemEnviou(api: ContractContext, purpose: str, token: str) -> None:
    file_id = api.create(token=token, purpose=purpose).json()["data"]["fileId"]

    response = api.get_file(file_id, token=token)

    assert response.status_code == 200
    assert response.json()["data"]["purpose"] == purpose


def test_AnexoDoChatSemFilesReadRetorna403AteParaQuemEnviou(api: ContractContext) -> None:
    # `getFile` exige `files.files.read`: o anexo e lido pelo Chat (ADR-054, item 6).
    file_id = api.create(token=CHAT_TOKEN, purpose="chatAttachment").json()["data"]["fileId"]

    response = api.get_file(file_id, token=CHAT_TOKEN)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "files.files.read"}


# SPEC-001 (T078, US5-c1): nome de quem enviou, resolvido em Usuarios.


def test_DetalheTrazONomeDeQuemEnviouComUmaConsulta(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    api.users.names = {UPLOADER_ID: "Ana Prado"}

    response = api.get_file(file_id, headers={"X-Correlation-ID": "corr-nome-1"})

    assert response.status_code == 200
    assert response.json()["data"].keys() == FILE_FIELDS | {"uploadedByName"}
    assert response.json()["data"]["uploadedByName"] == "Ana Prado"
    assert api.users.calls == [((UPLOADER_ID,), "corr-nome-1")]


def test_SemRespostaDeUsuariosODetalheVemSemONome(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.get_file(file_id)

    assert response.status_code == 200
    assert response.json()["data"].keys() == FILE_FIELDS


def test_QuemNaoPodeVerNaoGeraConsultaAUsuarios(api: ContractContext) -> None:
    file_id = api.create(purpose="profilePhoto").json()["data"]["fileId"]

    api.get_file(file_id, token=OTHER_UPLOADER_TOKEN)

    assert api.users.calls == []
