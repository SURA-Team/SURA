"""Contrato HTTP do `issueFileReadUrl` (consumo interno) e criterio da URL de 15 minutos."""

from __future__ import annotations

from dataclasses import replace
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    INVALID_TOKEN,
    STORAGE_ENDPOINT,
    UNAVAILABLE_TOKEN,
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


def test_ArquivoLiberadoRecebeUrlDeLeituraDe15Minutos(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.RELEASED)

    response = api.read_url(file_id)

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


def test_NaoExigePermissaoDeUsuario(api: ContractContext) -> None:
    # O consumidor autoriza o proprio recurso antes de chamar: basta um token aceito.
    file_id = _create_with_status(api, FileStatus.RELEASED)
    api.resolver.calls.clear()

    response = api.read_url(file_id)

    assert response.status_code == 200
    assert len(api.resolver.calls) == 1


def test_ArquivoEmQuarentenaRetorna409(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.read_url(file_id)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "FILE_IN_QUARANTINE",
        "message": "O arquivo ainda está em verificação.",
        "details": {},
    }


def test_ArquivoRemovidoRetorna404(api: ContractContext) -> None:
    file_id = _create_with_status(api, FileStatus.REMOVED)

    response = api.read_url(file_id)

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


def test_ArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.read_url("file-inexistente")

    assert response.status_code == 404
    assert _error(response) == {
        "code": "FILE_NOT_FOUND",
        "message": "Arquivo não encontrado.",
        "details": {},
    }


def test_IdentificadorLongoDemaisRetorna400(api: ContractContext) -> None:
    response = api.read_url("f" * 65)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "fileId"}


# Sem nenhum token, em `local` e `test`, e a chamada interna sem usuario
# (test_internal_operations_environment).
@pytest.mark.parametrize("token", [INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    response = api.read_url("file-1", token=token)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_AuthIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.read_url("file-1", token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503
