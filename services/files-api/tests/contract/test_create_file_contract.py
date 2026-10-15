"""Contrato HTTP do `createFile` e criterios de aceite de criacao da TASK-ARQ-001."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    INVALID_TOKEN,
    NO_SUBJECT_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    READER_TOKEN,
    SCOPED_TOKEN,
    STORAGE_ENDPOINT,
    UNAVAILABLE_TOKEN,
    UPLOADER_ID,
    ContractContext,
    omit,
)

from files_api.domain.file import FileStatus

FILE_UPLOAD_FIELDS = {"fileId", "status", "uploadUrl", "uploadUrlExpiresAt"}
MAX_SIZE_BYTES = 10_485_760


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def test_CriacaoDevolveFileIdEUrlAssinadaDeEscrita(api: ContractContext) -> None:
    response = api.create()

    assert response.status_code == 201
    body = response.json()
    assert body["success"] is True
    assert body["data"].keys() == FILE_UPLOAD_FIELDS
    assert body["data"]["fileId"].startswith("file-")
    assert body["data"]["status"] == "quarantined"
    assert body["data"]["uploadUrlExpiresAt"] == "2026-10-06T13:05:00Z"

    url = urlparse(body["data"]["uploadUrl"])
    query = parse_qs(url.query)
    assert f"{url.scheme}://{url.netloc}" == STORAGE_ENDPOINT
    assert url.path == f"/{BUCKET}/{body['data']['fileId']}"
    assert query["X-Amz-Expires"] == ["600"]
    assert query["X-Amz-SignedHeaders"] == ["content-length;content-type;host"]


def test_CriacaoGuardaORegistroEmQuarentenaComOResponsavelDoToken(api: ContractContext) -> None:
    file_id = api.create(purpose="profilePhoto").json()["data"]["fileId"]

    record = api.repository.get_by_id(file_id)

    assert record is not None
    assert record.status is FileStatus.QUARANTINED
    assert record.uploaded_by_id == UPLOADER_ID
    assert record.name == "Fachada da unidade Curitiba.jpg"
    assert record.size_bytes == 2457600
    assert record.purpose.value == "profilePhoto"


def test_CriacaoSemNomeEAceita(api: ContractContext) -> None:
    response = api.create(name=omit())

    assert response.status_code == 201
    assert api.repository.get_by_id(response.json()["data"]["fileId"]).name is None


@pytest.mark.parametrize("content_type", ["image/jpeg", "image/png", "image/webp", "image/heic"])
def test_CriacaoAceitaOsQuatroTipos(api: ContractContext, content_type: str) -> None:
    assert api.create(contentType=content_type).status_code == 201


def test_CriacaoAceitaExatamente10MB(api: ContractContext) -> None:
    assert api.create(sizeBytes=MAX_SIZE_BYTES).status_code == 201


def test_EnvioAcimaDe10MBERecusado(api: ContractContext) -> None:
    response = api.create(sizeBytes=MAX_SIZE_BYTES + 1)

    assert response.status_code == 400
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "sizeBytes"},
    }


@pytest.mark.parametrize(
    "content_type",
    ["image/gif", "application/pdf", "image/jpg", "IMAGE/JPEG", "image/svg+xml", ""],
)
def test_TipoNaoAceitoERecusadoCom400EValidationError(
    api: ContractContext,
    content_type: str,
) -> None:
    response = api.create(contentType=content_type)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "contentType"}
    # O valor recebido nunca volta na resposta (ADR-011).
    if content_type:
        assert content_type not in response.text


@pytest.mark.parametrize(
    ("overrides", "field"),
    [
        ({"sizeBytes": 0}, "sizeBytes"),
        ({"sizeBytes": -1}, "sizeBytes"),
        ({"sizeBytes": "2457600"}, "sizeBytes"),
        ({"sizeBytes": 2457600.0}, "sizeBytes"),
        ({"sizeBytes": True}, "sizeBytes"),
        ({"sizeBytes": omit()}, "sizeBytes"),
        ({"contentType": omit()}, "contentType"),
        ({"name": ""}, "name"),
        ({"name": "   "}, "name"),
        ({"name": "a" * 256}, "name"),
        ({"purpose": "avatar"}, "purpose"),
        ({"uploadedById": "user-99"}, "uploadedById"),
        ({"status": "released"}, "status"),
    ],
)
def test_CorpoInvalidoOuComCampoDesconhecidoRetorna400(
    api: ContractContext,
    overrides: dict[str, Any],
    field: str,
) -> None:
    response = api.create(**overrides)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


def test_SemTokenRetorna401SemConsultarAAuth(api: ContractContext) -> None:
    response = api.client.post("/api/v1/files", json={"contentType": "image/jpeg", "sizeBytes": 1})

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"
    assert api.resolver.calls == []


@pytest.mark.parametrize("token", [INVALID_TOKEN, NO_SUBJECT_TOKEN])
def test_TokenRecusadoOuSemResponsavelRetorna401(api: ContractContext, token: str) -> None:
    response = api.create(token=token)

    assert response.status_code == 401
    assert _error(response) == {
        "code": "AUTH_ACCESS_TOKEN_FAILED",
        "message": "Sessão inválida ou expirada.",
        "details": {},
    }


@pytest.mark.parametrize("token", [READER_TOKEN, SCOPED_TOKEN])
def test_SemPermissaoIrrestritaDeCriacaoRetorna403(api: ContractContext, token: str) -> None:
    response = api.create(token=token)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.create"},
    }


def test_SenhaTemporariaRetorna403(api: ContractContext) -> None:
    response = api.create(token=PASSWORD_CHANGE_TOKEN)

    assert response.status_code == 403
    assert _error(response)["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"


def test_AuthIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.create(token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503
    assert _error(response)["code"] == "AUTH_PERMISSION_RESOLUTION_UNAVAILABLE"


def test_CorrelacaoRecebidaChegaAAuth(api: ContractContext) -> None:
    api.client.post(
        "/api/v1/files",
        json={"contentType": "image/jpeg", "sizeBytes": 1},
        headers={**api.headers(), "X-Correlation-ID": "corr-arq-1"},
    )

    assert api.resolver.calls[-1][1] == "corr-arq-1"
