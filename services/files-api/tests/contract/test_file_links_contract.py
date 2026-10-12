"""Contrato HTTP proposto para o vinculo do arquivo (`linkFile` e `unlinkFile`).

As operacoes ainda nao estao no contrato aprovado de Arquivos: seguem a proposta
enviada para aprovacao no pull request da TASK-ARQ-001.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import pytest
from files_contract_support import INVALID_TOKEN, ContractContext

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


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    assert api.link("file-1", token=token).status_code == 401
    assert api.unlink("file-1", token=token).status_code == 401
