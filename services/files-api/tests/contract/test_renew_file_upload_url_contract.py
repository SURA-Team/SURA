"""Contrato HTTP do `renewFileUploadUrl` (SPEC-001, R2; T061). Cobre US3-c2 no servidor."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    CHAT_TOKEN,
    INVALID_TOKEN,
    OTHER_UPLOADER_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    UPLOAD_URL_TTL_SECONDS,
    UPLOADER_TOKEN,
    ContractContext,
)

from files_api.domain.file import FileStatus

VERIFIED_AT = datetime(2026, 10, 6, 13, 0, tzinfo=UTC)


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def test_NovaUrlParaOMesmoArquivoSemOutroRegistro(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    before = api.repository.get_by_id(file_id)

    response = api.renew(file_id)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"].keys() == {"fileId", "status", "uploadUrl", "uploadUrlExpiresAt"}
    assert body["data"]["fileId"] == file_id
    assert body["data"]["status"] == "quarantined"
    # Assinada as 12:55, com a mesma validade de `createFile` (10 minutos).
    assert body["data"]["uploadUrlExpiresAt"] == "2026-10-06T13:05:00Z"

    url = urlparse(body["data"]["uploadUrl"])
    assert url.path == f"/{BUCKET}/{file_id}"
    assert parse_qs(url.query)["X-Amz-Expires"] == [str(UPLOAD_URL_TTL_SECONDS)]
    # O registro continua o mesmo, com o tipo e o tamanho declarados.
    assert api.repository.get_by_id(file_id) == before


def test_ComOConteudoRecebidoESemConfirmacaoAindaRenova(api: ContractContext) -> None:
    # O conteudo chegou, mas a verificacao ainda nao comecou.
    assert api.renew(api.created_and_sent()).status_code == 200


def test_DepoisDePedidaAVerificacaoRetorna409(api: ContractContext) -> None:
    file_id = api.created_and_sent()
    record = api.repository.get_by_id(file_id)
    api.repository.save(replace(record, scan_requested_at=VERIFIED_AT))

    response = api.renew(file_id)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "FILE_UPLOAD_CLOSED",
        "message": "O envio deste arquivo já foi encerrado.",
        "details": {},
    }


@pytest.mark.parametrize("status", [FileStatus.RELEASED, FileStatus.REMOVED])
def test_ArquivoLiberadoOuRemovidoRetorna409(api: ContractContext, status: FileStatus) -> None:
    file_id = api.created_and_sent()
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))

    response = api.renew(file_id)

    assert response.status_code == 409
    assert _error(response)["code"] == "FILE_UPLOAD_CLOSED"


def test_QuemNaoCriouRecebe403ComAPermissaoDaFinalidade(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.renew(file_id, token=OTHER_UPLOADER_TOKEN)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "files.files.create"}


def test_QuemNaoCriouRecebe403TambemComOEnvioEncerrado(api: ContractContext) -> None:
    # A recusa vem antes da situacao: a resposta nao a revela.
    file_id = api.create().json()["data"]["fileId"]
    record = api.repository.get_by_id(file_id)
    api.repository.save(replace(record, status=FileStatus.RELEASED))

    assert api.renew(file_id, token=OTHER_UPLOADER_TOKEN).status_code == 403


def test_AnexoDoChatSegueAPermissaoDoAnexo(api: ContractContext) -> None:
    file_id = api.create(token=CHAT_TOKEN, purpose="chatAttachment").json()["data"]["fileId"]

    assert api.renew(file_id, token=CHAT_TOKEN).status_code == 200
    response = api.renew(file_id, token=UPLOADER_TOKEN)
    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "files.chatAttachments.create"}


def test_ArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.renew("file-inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


@pytest.mark.parametrize("token", [READER_TOKEN, SCOPED_TOKEN])
def test_SemPermissaoDeEnvioRecebe403SemRevelarSeOArquivoExiste(
    api: ContractContext, token: str
) -> None:
    assert api.renew("file-inexistente", token=token).status_code == 403


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    assert api.renew("file-1", token=token).status_code == 401


def test_IdentificadorLongoDemaisRetorna400(api: ContractContext) -> None:
    response = api.renew("f" * 65)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "fileId"}
