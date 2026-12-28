"""Operacoes de Arquivos consumidas pelo Chat para os anexos (SPEC-029, T006; R10).

Confere, contra `docs/04-contratos/openapi/arquivos.openapi.yaml`:

- `getFileSummary`: resumo sem conteudo nem URL, em qualquer situacao do arquivo, so
  para o consumidor `chat`;
- `linkFile` com `resourceType: chatMessage`: `authorUserId` obrigatorio, e so o
  `chatAttachment` enviado por essa pessoa e vinculado (ADR-054, item 11);
- `chat` como consumidor de `linkFile` e `unlinkFile`.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from files_contract_support import (
    CHAT_TOKEN,
    CHAT_UPLOADER_ID,
    INVALID_TOKEN,
    OTHER_UPLOADER_ID,
    UPLOADER_ID,
    ContractContext,
    omit,
)
from sura_common.contract_testing import assert_matches_contract
from sura_common.service_auth import ServiceTokenVerifier
from sura_common.service_auth.testing import ServiceTokenIssuer

from files_api.api.dependencies import get_files_settings
from files_api.api.internal_auth import (
    INTERNAL_OPERATION_CONSUMERS,
    SERVICE_IDENTIFIER,
    get_service_token_verifier,
)
from files_api.domain.file import FileStatus
from files_api.main import app
from files_api.settings import load_files_settings

CONTRACT = (
    Path(__file__).resolve().parents[4]
    / "docs/04-contratos/openapi/arquivos.openapi.yaml"
)
ISSUER = ServiceTokenIssuer()
CHAT = "chat"


@pytest.fixture(scope="module")
def contract() -> dict[str, Any]:
    return yaml.safe_load(CONTRACT.read_text(encoding="utf-8"))


def _operation(contract: dict[str, Any], path: str, method: str) -> dict[str, Any]:
    return contract["paths"][path][method]


def _summary_schema(contract: dict[str, Any]) -> dict[str, Any]:
    operation = _operation(contract, "/files/{fileId}/summary", "get")
    return operation["responses"]["200"]["content"]["application/json"]["schema"]


def _enum(contract: dict[str, Any], ref: str) -> list[str]:
    return contract["components"]["schemas"][ref.rsplit("/", 1)[-1]]["enum"]


def _chat_file(api: ContractContext, **overrides: Any) -> str:
    body = {"purpose": "chatAttachment", **overrides}
    response = api.create(token=CHAT_TOKEN, **body)
    assert response.status_code == 201
    return response.json()["data"]["fileId"]


def _link_chat(
    api: ContractContext, file_id: str, author: str | None, **kwargs: Any
) -> Any:
    params = {"authorUserId": author} if author is not None else None
    return api.link(
        file_id,
        resource_type="chatMessage",
        resource_id="msg-1",
        params=params,
        **kwargs,
    )


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def _assert_matches_summary_schema(
    contract: dict[str, Any], body: dict[str, Any]
) -> None:
    envelope = _summary_schema(contract)
    assert set(body) == set(envelope["required"])
    assert body["success"] is True

    data_schema = envelope["properties"]["data"]
    data = body["data"]
    assert set(data_schema["required"]) <= set(data)
    # `additionalProperties: false`: nada de conteudo nem URL no resumo.
    assert set(data) <= set(data_schema["properties"])
    properties = data_schema["properties"]
    assert data["purpose"] in _enum(contract, properties["purpose"]["$ref"])
    assert data["contentType"] in _enum(contract, properties["contentType"]["$ref"])
    assert data["status"] in _enum(contract, properties["status"]["$ref"])
    assert isinstance(data["sizeBytes"], int)
    assert data["sizeBytes"] >= properties["sizeBytes"]["minimum"]


# --- Consumidores e parametros do contrato ---


def test_ConsumidoresDoCodigoSaoOsDoContrato(contract: dict[str, Any]) -> None:
    operations = {
        "linkFile": ("/files/{fileId}/links/{resourceType}/{resourceId}", "put"),
        "unlinkFile": ("/files/{fileId}/links/{resourceType}/{resourceId}", "delete"),
        "getFileSummary": ("/files/{fileId}/summary", "get"),
    }

    for operation_id, (path, method) in operations.items():
        operation = _operation(contract, path, method)
        assert operation["operationId"] == operation_id
        assert operation["security"] == [{"serviceToken": []}]
        assert_matches_contract(
            INTERNAL_OPERATION_CONSUMERS[operation_id],
            operation["x-sura-consumidor"],
            operation,
            operation_id,
        )

    assert CHAT in INTERNAL_OPERATION_CONSUMERS["linkFile"]
    assert CHAT in INTERNAL_OPERATION_CONSUMERS["unlinkFile"]
    assert INTERNAL_OPERATION_CONSUMERS["getFileSummary"] == {CHAT}


def test_AuthorUserIdEParametroOpcionalDeConsultaDoLinkFile(
    contract: dict[str, Any],
) -> None:
    operation = _operation(
        contract, "/files/{fileId}/links/{resourceType}/{resourceId}", "put"
    )
    parameter = next(
        p for p in operation["parameters"] if p.get("name") == "authorUserId"
    )

    assert parameter["in"] == "query"
    assert parameter["required"] is False
    assert parameter["schema"]["maxLength"] == 64


# --- getFileSummary ---


def test_ResumoDevolveOsCamposDoContrato(
    api: ContractContext, contract: dict[str, Any]
) -> None:
    # Documento so e aceito com varredura configurada (ADR-053, item 2).
    api.policy.scan_configured = True
    file_id = _chat_file(
        api, name="Relatorio.pdf", contentType="application/pdf", sizeBytes=1000
    )

    response = api.summary(file_id)

    assert response.status_code == 200
    body = response.json()
    _assert_matches_summary_schema(contract, body)
    assert body["data"] == {
        "id": file_id,
        "name": "Relatorio.pdf",
        "purpose": "chatAttachment",
        "contentType": "application/pdf",
        "sizeBytes": 1000,
        "status": "quarantined",
        "uploadedById": CHAT_UPLOADER_ID,
    }


def test_ResumoSemNomeOmiteOCampo(
    api: ContractContext, contract: dict[str, Any]
) -> None:
    file_id = api.create(purpose="profilePhoto", name=omit()).json()["data"]["fileId"]

    body = api.summary(file_id).json()

    _assert_matches_summary_schema(contract, body)
    assert "name" not in body["data"]
    assert body["data"]["uploadedById"] == UPLOADER_ID


@pytest.mark.parametrize(
    "status", [FileStatus.QUARANTINED, FileStatus.RELEASED, FileStatus.REMOVED]
)
def test_ResumoAtendeOArquivoEmQualquerSituacao(
    api: ContractContext, contract: dict[str, Any], status: FileStatus
) -> None:
    file_id = _chat_file(api)
    api.repository.save(replace(api.repository.get_by_id(file_id), status=status))

    response = api.summary(file_id)

    assert response.status_code == 200
    _assert_matches_summary_schema(contract, response.json())
    assert response.json()["data"]["status"] == status.value


def test_ResumoDeArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.summary("file-inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


def test_ResumoComTokenInvalidoRetorna401(api: ContractContext) -> None:
    # Sem nenhum token, em `local` e `test`, e a chamada interna sem usuario
    # (test_internal_operations_environment).
    assert api.summary("file-1", token=INVALID_TOKEN).status_code == 401


# --- linkFile com chatMessage ---


def test_VinculaOAnexoDoChatEnviadoPeloAutor(api: ContractContext) -> None:
    file_id = _chat_file(api)

    first = _link_chat(api, file_id, CHAT_UPLOADER_ID)
    again = _link_chat(api, file_id, CHAT_UPLOADER_ID)

    assert first.status_code == 204
    assert first.content == b""
    assert again.status_code == 204
    assert api.repository.has_links(file_id)


def test_ArquivoEmQuarentenaPodeSerVinculadoAMensagem(api: ContractContext) -> None:
    file_id = _chat_file(api)
    assert api.repository.get_by_id(file_id).status is FileStatus.QUARANTINED

    assert _link_chat(api, file_id, CHAT_UPLOADER_ID).status_code == 204


def test_SemAuthorUserIdComChatMessageRetorna400(api: ContractContext) -> None:
    file_id = _chat_file(api)

    response = _link_chat(api, file_id, None)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["details"] == {"field": "authorUserId"}
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("author", ["", "u" * 65])
def test_AuthorUserIdForaDoFormatoRetorna400(api: ContractContext, author: str) -> None:
    file_id = _chat_file(api)

    response = _link_chat(api, file_id, author)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "authorUserId"}
    assert not api.repository.has_links(file_id)


def test_AnexoDeOutraPessoaRetorna404SemRevelarOArquivo(api: ContractContext) -> None:
    file_id = _chat_file(api)

    response = _link_chat(api, file_id, OTHER_UPLOADER_ID)

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"
    assert not api.repository.has_links(file_id)


@pytest.mark.parametrize("purpose", ["general", "profilePhoto", "propertyPhoto"])
def test_ArquivoQueNaoEAnexoDoChatRetorna404(
    api: ContractContext, purpose: str
) -> None:
    # Mesmo quem enviou nao vincula a mensagem um arquivo de outra finalidade.
    file_id = api.create(purpose=purpose).json()["data"]["fileId"]

    response = _link_chat(api, file_id, UPLOADER_ID)

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"
    assert not api.repository.has_links(file_id)


def test_AnexoInexistenteOuRemovidoRetorna404(api: ContractContext) -> None:
    removed = _chat_file(api)
    api.repository.save(
        replace(api.repository.get_by_id(removed), status=FileStatus.REMOVED)
    )

    assert _link_chat(api, "file-inexistente", CHAT_UPLOADER_ID).status_code == 404
    assert _link_chat(api, removed, CHAT_UPLOADER_ID).status_code == 404


def test_AuthorUserIdEIgnoradoNosDemaisTipos(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.link(file_id, params={"authorUserId": OTHER_UPLOADER_ID})

    assert response.status_code == 204
    assert api.repository.has_links(file_id)


def test_DesvinculaOAnexoDaMensagemSemAuthorUserId(api: ContractContext) -> None:
    file_id = _chat_file(api)
    _link_chat(api, file_id, CHAT_UPLOADER_ID)

    response = api.unlink(file_id, resource_type="chatMessage", resource_id="msg-1")

    assert response.status_code == 204
    assert not api.repository.has_links(file_id)


# --- Token de servico do Chat fora de `local` e `test` (ADR-031) ---


@pytest.fixture
def homologacao() -> None:
    settings = load_files_settings(
        {"SURA_ENV": "homologacao", "SERVICE_CLIENT_SECRET": "segredo-arquivos"}
    )
    verifier = ServiceTokenVerifier(
        fetch_jwks=ISSUER.jwks, issuer=settings.jwt_issuer, audience=SERVICE_IDENTIFIER
    )
    app.dependency_overrides[get_files_settings] = lambda: settings
    app.dependency_overrides[get_service_token_verifier] = lambda: verifier


def _service_headers(caller: str) -> dict[str, str]:
    token = ISSUER.issue(caller=caller, audience=SERVICE_IDENTIFIER)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.usefixtures("homologacao")
def test_ChatComTokenDeServicoConsultaVinculaEDesvincula(api: ContractContext) -> None:
    file_id = _chat_file(api)
    headers = _service_headers(CHAT)
    links = f"/api/v1/files/{file_id}/links/chatMessage/msg-1"

    summary = api.client.get(f"/api/v1/files/{file_id}/summary", headers=headers)
    linked = api.client.put(
        links, params={"authorUserId": CHAT_UPLOADER_ID}, headers=headers
    )
    assert api.repository.has_links(file_id)
    unlinked = api.client.delete(links, headers=headers)

    assert summary.status_code == 200
    assert linked.status_code == 204
    assert unlinked.status_code == 204
    assert not api.repository.has_links(file_id)


@pytest.mark.usefixtures("homologacao")
@pytest.mark.parametrize(
    "caller", ["estrutura-organizacional", "usuarios", "gerenciamento-de-tarefas"]
)
def test_ResumoSoAtendeOChat(api: ContractContext, caller: str) -> None:
    file_id = _chat_file(api)

    response = api.client.get(
        f"/api/v1/files/{file_id}/summary", headers=_service_headers(caller)
    )

    assert response.status_code == 403
    assert _error(response)["code"] == "FORBIDDEN"
