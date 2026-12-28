"""Contrato HTTP do `getFilePreviewUrl` e criterios de leitura da TASK-ARQ-003."""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    CHAT_TOKEN,
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    OTHER_UPLOADER_TOKEN,
    SCOPED_READER_TOKEN,
    STORAGE_ENDPOINT,
    UNAVAILABLE_TOKEN,
    UPLOADER_TOKEN,
    ContractContext,
)

from files_api.domain.file import FileStatus


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def _create_with_status(api: ContractContext, status: FileStatus) -> str:
    file_id = api.create().json()["data"]["fileId"]
    # A liberacao e da quarentena (TASK-ARQ-002); aqui o registro e preparado direto.
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))
    return file_id


def test_ArquivoLiberadoRecebeAcessoDeLeituraDe15Minutos(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.RELEASED)

    response = api.preview_url(file_id)

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"].keys() == {"url", "expiresAt"}
    # Assinada as 12:55: vale ate 13:10.
    assert body["data"]["expiresAt"] == "2026-10-06T13:10:00Z"

    url = urlparse(body["data"]["url"])
    query = parse_qs(url.query)
    assert f"{url.scheme}://{url.netloc}" == STORAGE_ENDPOINT
    assert url.path == f"/{BUCKET}/{file_id}"
    assert query["X-Amz-Expires"] == ["900"]


def test_ArquivoEmVerificacaoERecusadoCom409(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.preview_url(file_id)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "FILE_IN_QUARANTINE",
        "message": "O arquivo ainda está em verificação.",
        "details": {},
    }


@pytest.mark.parametrize("token", [CREATE_ONLY_TOKEN, SCOPED_READER_TOKEN])
def test_SemPermissaoDeVisualizacaoRetorna403Forbidden(api: ContractContext, token: str) -> None:
    file_id = _create_with_status(api, FileStatus.RELEASED)

    response = api.preview_url(file_id, token=token)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.read"},
    }


def test_SemPermissaoNaoRevelaASituacaoDoArquivo(api: ContractContext) -> None:
    # Em quarentena, quem nao pode visualizar recebe 403, e nao 409.
    file_id = api.create().json()["data"]["fileId"]

    response = api.preview_url(file_id, token=CREATE_ONLY_TOKEN)

    assert response.status_code == 403


def test_PermissaoVerificadaPelaAuthApiAPartirDoToken(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.RELEASED)
    api.resolver.calls.clear()

    api.preview_url(file_id)

    assert [token for token, _ in api.resolver.calls] == ["token-leitura"]


def test_ArquivoRemovidoRetorna404(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.REMOVED)

    response = api.preview_url(file_id)

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


def test_ArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.preview_url("file-inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


def test_IdentificadorLongoDemaisRetorna400(api: ContractContext) -> None:
    response = api.preview_url("f" * 65)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "fileId"}


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    response = api.preview_url("file-1", token=token)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_AuthIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.preview_url("file-1", token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503


def _create_profile_photo(api: ContractContext, status: FileStatus) -> str:
    file_id = api.create(purpose="profilePhoto").json()["data"]["fileId"]
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))
    return file_id


def test_FotoDePerfilLiberadaRecebeAcessoParaQuemEnviou(api: ContractContext) -> None:
    file_id = _create_profile_photo(api, FileStatus.RELEASED)

    response = api.preview_url(file_id, token=UPLOADER_TOKEN)

    assert response.status_code == 200
    assert response.json()["data"].keys() == {"url", "expiresAt"}


def test_FotoDePerfilDeOutraPessoaRetorna403SemUrl(api: ContractContext) -> None:
    file_id = _create_profile_photo(api, FileStatus.RELEASED)

    response = api.preview_url(file_id)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.read"},
    }
    assert "url" not in response.text


def test_FotoDePerfilDeOutraPessoaNaoRevelaASituacao(api: ContractContext) -> None:
    # Em quarentena, a outra pessoa recebe 403, e nao 409.
    file_id = _create_profile_photo(api, FileStatus.QUARANTINED)

    response = api.preview_url(file_id)

    assert response.status_code == 403


def test_DocumentoEmVerificacaoNaoRecebeUrl(api: ContractContext) -> None:
    # SPEC-001 (T050, US2-c5): em verificacao, nunca ha acesso ao conteudo.
    api.policy.scan_configured = True
    file_id = api.create(
        contentType="application/pdf", sizeBytes=1000, name="relatorio.pdf"
    ).json()["data"]["fileId"]

    response = api.preview_url(file_id)

    assert response.status_code == 409
    assert _error(response)["code"] == "FILE_IN_QUARANTINE"
    assert "url" not in response.text


# SPEC-001 (T068): visibilidade por finalidade (ADR-054, item 6).


@pytest.mark.parametrize("status", list(FileStatus))
@pytest.mark.parametrize("purpose", ["propertyPhoto", "chatAttachment"])
def test_FotoDaPropriedadeEAnexoDeOutraPessoaNaoRecebemUrl(
    api: ContractContext, purpose: str, status: FileStatus
) -> None:
    token = CHAT_TOKEN if purpose == "chatAttachment" else UPLOADER_TOKEN
    file_id = api.create(token=token, purpose=purpose).json()["data"]["fileId"]
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))

    response = api.preview_url(file_id, token=OTHER_UPLOADER_TOKEN)

    # O removido nao tem conteudo a servir e responde como inexistente, para qualquer pessoa.
    assert response.status_code == (404 if status is FileStatus.REMOVED else 403)
    assert "url" not in response.text


def test_FotoDaPropriedadeRecebeAcessoParaQuemEnviou(api: ContractContext) -> None:
    file_id = api.create(purpose="propertyPhoto").json()["data"]["fileId"]
    api.repository.save(
        replace(api.repository.get_by_id(file_id), status=FileStatus.RELEASED)
    )

    assert api.preview_url(file_id, token=UPLOADER_TOKEN).status_code == 200
