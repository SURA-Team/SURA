"""Contrato HTTP do `createFile` e criterios de aceite de criacao da TASK-ARQ-001."""

from __future__ import annotations

from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    CHAT_TOKEN,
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


@pytest.mark.parametrize("purpose", ["profilePhoto", "propertyPhoto"])
def test_CriacaoSemNomeEAceitaForaDaBiblioteca(api: ContractContext, purpose: str) -> None:
    response = api.create(name=omit(), purpose=purpose)

    assert response.status_code == 201
    assert api.repository.get_by_id(response.json()["data"]["fileId"]).name is None


@pytest.mark.parametrize("purpose", [omit(), "general"])
def test_BibliotecaExigeNome(api: ContractContext, purpose: Any) -> None:
    # SPEC-001, FR-006 e T4: o nome e o unico detalhe do envio da biblioteca. Cobre
    # US1-c5 no servidor.
    response = api.create(name=omit(), purpose=purpose)

    assert response.status_code == 400
    assert _error(response) == {
        "code": "VALIDATION_ERROR",
        "message": "Um ou mais campos são inválidos.",
        "details": {"field": "name"},
    }


@pytest.mark.parametrize("name", ["Relatório\x00.pdf", "linha\nquebrada", "tab\tinterno"])
def test_NomeComCaractereDeControleERecusado(api: ContractContext, name: str) -> None:
    response = api.create(name=name)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "name"}
    assert name not in response.text


def test_NomeTiraOsEspacosDasPontas(api: ContractContext) -> None:
    file_id = api.create(name="  Manual.pdf  ").json()["data"]["fileId"]

    assert api.repository.get_by_id(file_id).name == "Manual.pdf"


def test_NomeComExatamente255CaracteresEAceito(api: ContractContext) -> None:
    assert api.create(name="a" * 255).status_code == 201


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
    ["image/gif", "image/jpg", "IMAGE/JPEG", "image/svg+xml", "application/zip", ""],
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
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_CorrelacaoRecebidaChegaAAuth(api: ContractContext) -> None:
    api.client.post(
        "/api/v1/files",
        json={"contentType": "image/jpeg", "sizeBytes": 1},
        headers={**api.headers(), "X-Correlation-ID": "corr-arq-1"},
    )

    assert api.resolver.calls[-1][1] == "corr-arq-1"


# SPEC-001: tipos e tamanhos por finalidade e por ambiente (ADR-015, ADR-053 e ADR-054).

DOCUMENT_TYPES = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "text/csv",
]
MAX_DOCUMENT_SIZE_BYTES = 26_214_400


@pytest.mark.parametrize("content_type", DOCUMENT_TYPES)
def test_DocumentoSemVarreduraConfiguradaERecusadoComoTipoNaoAceito(
    api: ContractContext, content_type: str
) -> None:
    # ADR-053, item 2: sem varredura configurada, documento e tipo nao aceito.
    response = api.create(contentType=content_type, name="Manual")

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "contentType"}


@pytest.mark.parametrize("content_type", DOCUMENT_TYPES)
def test_DocumentoComVarreduraConfiguradaEAceitoNaBiblioteca(
    api: ContractContext, content_type: str
) -> None:
    api.policy.scan_configured = True

    response = api.create(contentType=content_type, name="Manual", sizeBytes=MAX_DOCUMENT_SIZE_BYTES)

    assert response.status_code == 201


def test_DocumentoAcimaDe25MBERecusadoPeloEsquema(api: ContractContext) -> None:
    api.policy.scan_configured = True

    response = api.create(contentType="application/pdf", sizeBytes=MAX_DOCUMENT_SIZE_BYTES + 1)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "sizeBytes"}


@pytest.mark.parametrize("purpose", ["profilePhoto", "propertyPhoto"])
def test_FotoSoAceitaImagem(api: ContractContext, purpose: str) -> None:
    api.policy.scan_configured = True

    response = api.create(contentType="application/pdf", purpose=purpose)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "contentType"}


def test_AudioSoNoAnexoDoChat(api: ContractContext) -> None:
    api.policy.scan_configured = True

    biblioteca = api.create(contentType="audio/mp4")
    chat = api.create(token=CHAT_TOKEN, contentType="audio/mp4", purpose="chatAttachment")

    assert biblioteca.status_code == 400
    assert _error(biblioteca)["details"] == {"field": "contentType"}
    assert chat.status_code == 201


def test_ImagemAcimaDe10MBERecusadaMesmoComVarredura(api: ContractContext) -> None:
    # Cobre US1-c4 no servidor: o limite e o do tipo, e nao o maximo do esquema.
    api.policy.scan_configured = True

    response = api.create(sizeBytes=MAX_SIZE_BYTES + 1)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "sizeBytes"}


def test_AnexoDoChatExigeAPermissaoPropria(api: ContractContext) -> None:
    # ADR-054, item 4: `files.files.create` nao cria anexo do Chat. Cobre US1-c8.
    response = api.create(purpose="chatAttachment")

    assert response.status_code == 403
    assert _error(response)["details"] == {
        "requiredPermission": "files.chatAttachments.create"
    }


def test_PermissaoDoAnexoNaoCriaArquivoDaBiblioteca(api: ContractContext) -> None:
    response = api.create(token=CHAT_TOKEN)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "files.files.create"}


def test_SemPermissaoORecusoVemAntesDaPolitica(api: ContractContext) -> None:
    # Quem nao pode enviar nao descobre o que a politica aceitaria.
    response = api.create(token=READER_TOKEN, contentType="application/pdf", name=omit())

    assert response.status_code == 403
