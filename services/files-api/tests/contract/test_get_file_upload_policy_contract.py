"""Contrato HTTP do `getFileUploadPolicy` (SPEC-001, FR-002; ADR-053, item 2)."""

from __future__ import annotations

from typing import Any

from files_contract_support import CHAT_TOKEN, INVALID_TOKEN, ContractContext

IMAGES = ["image/jpeg", "image/png", "image/webp", "image/heic"]
DOCUMENTS = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/plain",
    "text/csv",
]
IMAGE_MAX = 10_485_760
DOCUMENT_MAX = 26_214_400


def _purposes(response: Any) -> dict[str, list[dict[str, Any]]]:
    body = response.json()
    assert body["success"] is True
    assert body["data"].keys() == {"purposes"}
    return {item["purpose"]: item["types"] for item in body["data"]["purposes"]}


def test_SemVarreduraSoImagemEmTodaFinalidade(api: ContractContext) -> None:
    response = api.upload_policy()

    assert response.status_code == 200
    purposes = _purposes(response)
    assert list(purposes) == ["general", "profilePhoto", "propertyPhoto", "chatAttachment"]
    for types in purposes.values():
        assert types == [{"contentType": ct, "maxSizeBytes": IMAGE_MAX} for ct in IMAGES]


def test_ComVarreduraDocumentoNaBibliotecaEAudioNoChat(api: ContractContext) -> None:
    api.policy.scan_configured = True

    purposes = _purposes(api.upload_policy())

    images = [{"contentType": ct, "maxSizeBytes": IMAGE_MAX} for ct in IMAGES]
    documents = [{"contentType": ct, "maxSizeBytes": DOCUMENT_MAX} for ct in DOCUMENTS]
    audio = {"contentType": "audio/mp4", "maxSizeBytes": DOCUMENT_MAX, "maxDurationSeconds": 300}
    assert purposes["general"] == images + documents
    assert purposes["profilePhoto"] == images
    assert purposes["propertyPhoto"] == images
    assert purposes["chatAttachment"] == [*images, *documents, audio]


def test_SoOAccessTokenSemPermissaoDoCatalogo(api: ContractContext) -> None:
    # A politica nao e dado sensivel: basta estar autenticado (contrato de Arquivos).
    assert api.upload_policy(token=CHAT_TOKEN).status_code == 200


def test_SemTokenOuComTokenRecusadoRetorna401(api: ContractContext) -> None:
    for token in (None, INVALID_TOKEN):
        response = api.upload_policy(token=token)

        assert response.status_code == 401
        assert response.json()["error"]["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_ParametroDesconhecidoRetorna400(api: ContractContext) -> None:
    response = api.upload_policy(purpose="general")

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
