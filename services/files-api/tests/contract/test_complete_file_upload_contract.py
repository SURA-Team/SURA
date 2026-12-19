"""Contrato HTTP do `completeFileUpload` (SPEC-001, R1). Cobre US1-c7 no servidor."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any

import pytest
from files_contract_support import (
    CHAT_TOKEN,
    INVALID_TOKEN,
    OTHER_UPLOADER_TOKEN,
    READER_TOKEN,
    UPLOADER_ID,
    ContractContext,
)

FILE_FIELDS = {"id", "name", "contentType", "purpose", "status", "uploadedById", "uploadedAt", "sizeBytes"}


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def test_ConteudoRecebidoResponde202ComOArquivoEIniciaAVerificacao(api: ContractContext) -> None:
    file_id = api.created_and_sent()

    response = api.complete(file_id, headers={"X-Correlation-ID": "corr-envio-1"})

    assert response.status_code == 202
    body = response.json()
    assert body["success"] is True
    assert body["data"].keys() == FILE_FIELDS
    assert body["data"]["id"] == file_id
    assert body["data"]["status"] == "quarantined"
    assert body["data"]["uploadedById"] == UPLOADER_ID
    # A verificacao roda depois da resposta, com a correlacao da requisicao (R1).
    assert api.verification.started == [(file_id, "corr-envio-1")]
    assert api.events.completed == [(file_id, "corr-envio-1")]


def test_SemOConteudoRetorna409FileContentNotReceived(api: ContractContext) -> None:
    file_id = api.create().json()["data"]["fileId"]

    response = api.complete(file_id)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "FILE_CONTENT_NOT_RECEIVED",
        "message": "O conteúdo do arquivo ainda não foi recebido.",
        "details": {},
    }
    assert api.verification.started == []


def test_RepetirAConfirmacaoNaoIniciaOutraVerificacao(api: ContractContext) -> None:
    file_id = api.created_and_sent()
    api.complete(file_id)
    # A verificacao ja pediu a varredura: o registro nao aguarda mais verificacao.
    record = api.repository.get_by_id(file_id)
    api.repository.save(replace(record, scan_requested_at=datetime(2026, 10, 6, tzinfo=UTC)))

    response = api.complete(file_id)

    assert response.status_code == 202
    assert response.json()["data"]["status"] == "quarantined"
    assert len(api.verification.started) == 1


def test_ConfirmarDeNovoEnquantoAVerificacaoRodaNaoAgendaOutra(api: ContractContext) -> None:
    # Revisao da SPEC-001: duas confirmacoes seguidas, sem mexer no registro.
    file_id = api.created_and_sent()

    first = api.complete(file_id)
    second = api.complete(file_id)

    assert first.status_code == second.status_code == 202
    assert [started for started, _ in api.verification.started] == [file_id]


def test_SemPermissaoDeEnvioRecebe403SemRevelarSeOArquivoExiste(api: ContractContext) -> None:
    # O leitor nao tem permissao de envio: 403, e nao 404, para um arquivo que nao existe.
    response = api.complete("00000000-0000-0000-0000-000000000000", token=READER_TOKEN)

    assert response.status_code == 403


def test_ArquivoRemovidoResponde202ComASituacaoRemoved(api: ContractContext) -> None:
    file_id = api.created_and_sent()
    record = api.repository.get_by_id(file_id)
    api.repository.save(record.removed(datetime(2026, 10, 6, tzinfo=UTC)))

    response = api.complete(file_id)

    assert response.status_code == 202
    assert response.json()["data"]["status"] == "removed"
    assert api.verification.started == []


def test_OutraPessoaRecebe403ComAPermissaoDaFinalidade(api: ContractContext) -> None:
    file_id = api.created_and_sent()

    response = api.complete(file_id, token=OTHER_UPLOADER_TOKEN)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "files.files.create"}
    assert api.verification.started == []


def test_SemAPermissaoDaFinalidadeRecebe403(api: ContractContext) -> None:
    file_id = api.created_and_sent()

    response = api.complete(file_id, token=READER_TOKEN)

    assert response.status_code == 403


def test_AnexoDoChatSegueAPermissaoDoAnexo(api: ContractContext) -> None:
    file_id = api.created_and_sent(token=CHAT_TOKEN, purpose="chatAttachment")

    assert api.complete(file_id, token=CHAT_TOKEN).status_code == 202
    response = api.complete(file_id)
    assert response.status_code == 403
    assert _error(response)["details"] == {
        "requiredPermission": "files.chatAttachments.create"
    }


def test_ArquivoInexistenteRetorna404(api: ContractContext) -> None:
    response = api.complete("file-inexistente")

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenOuComTokenRecusadoRetorna401(api: ContractContext, token: str | None) -> None:
    response = api.complete("file-1", token=token)

    assert response.status_code == 401


def test_IdentificadorLongoDemaisRetorna400(api: ContractContext) -> None:
    response = api.complete("f" * 65)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": "fileId"}
