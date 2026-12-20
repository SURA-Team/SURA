"""Contrato HTTP do vinculo do arquivo (`linkFile` e `unlinkFile`).

Segue o contrato de Arquivos aprovado na revisao tecnica da TASK-ARQ-001, com
`resourceType` em lista fechada.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from files_contract_support import (
    CHAT_TOKEN,
    CHAT_UPLOADER_ID,
    INVALID_TOKEN,
    ContractContext,
)

from files_api.domain.file import FileStatus


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def test_VincularRetorna204SemCorpo(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.link(file_id)

    assert response.status_code == 204
    assert response.content == b""
    assert api.repository.has_links(file_id)


def test_VincularEDesvincularSaoIdempotentes(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    assert api.link(file_id).status_code == 204
    assert api.link(file_id).status_code == 204
    assert api.unlink(file_id).status_code == 204
    assert api.unlink(file_id).status_code == 204
    assert not api.repository.has_links(file_id)


def test_VincularArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.link("file-inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


def test_VincularArquivoRemovidoRetorna404(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]
    api.repository.save(
        replace(api.repository.get_by_id(file_id), status=FileStatus.REMOVED)
    )

    assert api.link(file_id).status_code == 404


def test_DesvincularArquivoInexistenteRetorna404(api: ContractContext) -> None:
    assert api.unlink("file-inexistente").status_code == 404


@pytest.mark.parametrize(
    ("resource_type", "resource_id", "field"),
    [
        ("Property", "prop-1", "resourceType"),
        ("1property", "prop-1", "resourceType"),
        ("property_photo", "prop-1", "resourceType"),
        ("p" * 65, "prop-1", "resourceType"),
        ("property", "prop 1", "resourceId"),
        ("property", "r" * 129, "resourceId"),
    ],
)
def test_RecursoInvalidoRetorna400(
    api: ContractContext,
    resource_type: str,
    resource_id: str,
    field: str,
) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.link(file_id, resource_type=resource_type, resource_id=resource_id)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("resource_type", ["property", "userProfile", "chatMessage"])
def test_TiposDaListaDoContratoSaoAceitos(api: ContractContext, resource_type: str) -> None:
    # `chatMessage` so vincula o anexo do Chat de quem escreveu a mensagem (SPEC-029).
    if resource_type == "chatMessage":
        file_id = api.create(token=CHAT_TOKEN, purpose="chatAttachment").json()["data"][
            "fileId"
        ]
    else:
        file_id = api.create().json()["data"]["fileId"]

    response = api.link(
        file_id,
        resource_type=resource_type,
        params={"authorUserId": CHAT_UPLOADER_ID} if resource_type == "chatMessage" else None,
    )

    assert response.status_code == 204
    assert api.repository.has_links(file_id)
    assert api.unlink(file_id, resource_type=resource_type).status_code == 204
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
@pytest.mark.parametrize("resource_type", ["photo", "userprofile", "propertyPhoto"])
def test_TipoForaDaListaDoContratoRetorna400ValidationError(
    api: ContractContext,
    method: str,
    resource_type: str,
) -> None:
    # Bem formado, mas fora da lista fechada: sai como 400 VALIDATION_ERROR (ADR-011),
    # e nao como o 422 padrao do FastAPI.
    file_id = api.create().json()["data"]["fileId"]

    response = api.link(file_id, resource_type=resource_type, method=method)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "resourceType"}
    assert not api.repository.has_links(file_id)


# Sem nenhum token, em `local` e `test`, e a chamada interna sem usuario
# (test_internal_operations_environment).
@pytest.mark.parametrize("token", [INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    assert api.link("file-1", token=token).status_code == 401
    assert api.unlink("file-1", token=token).status_code == 401
