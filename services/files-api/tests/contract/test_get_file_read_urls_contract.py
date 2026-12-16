"""Contrato HTTP do `getFileReadUrls` (SPEC-001, FR-022 e D2; T080). Cobre US5-c3."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from files_contract_support import (
    BUCKET,
    CHAT_TOKEN,
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    READER_TOKEN,
    UPLOADER_ID,
    UPLOADER_TOKEN,
    ContractContext,
)

from files_api.domain.file import (
    FileContentType,
    FileLink,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)

NOW = datetime(2026, 10, 6, 12, 0, tzinfo=UTC)


def _file(
    api: ContractContext,
    file_id: str,
    purpose: FilePurpose = FilePurpose.GENERAL,
    status: FileStatus = FileStatus.RELEASED,
    linked_to: str | None = None,
) -> None:
    record = FileRecord.create(
        file_id=file_id,
        data=NewFile(FileContentType.JPEG, 1000, purpose, name="foto.jpg"),
        uploaded_by_id=UPLOADER_ID,
        now=NOW,
    )
    if linked_to is not None:
        api.repository.save(record)
        api.repository.add_link(FileLink(file_id, linked_to, "user-10", NOW))
    api.repository.save(replace(record, status=status))


def _ids(response: Any) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["fileId"] for item in response.json()["data"]["items"]]


def test_SoOsLiberadosNaOrdemPedidaESemRepetir(api: ContractContext) -> None:
    _file(api, "f-1")
    _file(api, "f-2")
    _file(api, "em-verificacao", status=FileStatus.QUARANTINED)
    _file(api, "removido", status=FileStatus.REMOVED)

    response = api.read_urls(
        {"fileIds": ["f-2", "removido", "inexistente", "f-1", "em-verificacao", "f-2"]}
    )

    assert _ids(response) == ["f-2", "f-1"]
    assert response.json()["success"] is True


def test_CadaUrlValeQuinzeMinutos(api: ContractContext) -> None:
    _file(api, "f-1")

    [item] = api.read_urls({"fileIds": ["f-1"]}).json()["data"]["items"]

    assert item.keys() == {"fileId", "url", "expiresAt"}
    # Assinada as 12:55: vale ate 13:10.
    assert item["expiresAt"] == "2026-10-06T13:10:00Z"
    url = urlparse(item["url"])
    assert url.path == f"/{BUCKET}/f-1"
    assert parse_qs(url.query)["X-Amz-Expires"] == ["900"]


def test_FotoDePerfilDeOutraPessoaSoComASessaoAtiva(api: ContractContext) -> None:
    # D2: sem nenhuma permissao `files.files.read`; basta a sessao e o vinculo vigente.
    _file(api, "atual", FilePurpose.PROFILE_PHOTO, linked_to="userProfile")
    _file(api, "trocada", FilePurpose.PROFILE_PHOTO)

    for token in (CHAT_TOKEN, CREATE_ONLY_TOKEN):
        assert _ids(api.read_urls({"fileIds": ["atual", "trocada"]}, token=token)) == ["atual"]
    # Quem enviou recebe as duas.
    assert _ids(api.read_urls({"fileIds": ["atual", "trocada"]}, token=UPLOADER_TOKEN)) == [
        "atual",
        "trocada",
    ]


def test_FotoDePerfilEmVerificacaoNaoVai(api: ContractContext) -> None:
    _file(
        api,
        "foto",
        FilePurpose.PROFILE_PHOTO,
        status=FileStatus.QUARANTINED,
        linked_to="userProfile",
    )

    assert _ids(api.read_urls({"fileIds": ["foto"]})) == []


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_FotoDaPropriedadeEAnexoSoParaQuemEnviou(
    api: ContractContext, purpose: FilePurpose
) -> None:
    _file(api, "f-1", purpose, linked_to="property")

    assert _ids(api.read_urls({"fileIds": ["f-1"]}, token=READER_TOKEN)) == []
    assert _ids(api.read_urls({"fileIds": ["f-1"]}, token=UPLOADER_TOKEN)) == ["f-1"]


def test_BibliotecaSemFilesReadNaoVaiENaoGeraErro(api: ContractContext) -> None:
    _file(api, "f-1")

    assert _ids(api.read_urls({"fileIds": ["f-1"]}, token=CREATE_ONLY_TOKEN)) == []


def test_CemIdentificadoresSaoAceitos(api: ContractContext) -> None:
    assert _ids(api.read_urls({"fileIds": [f"f-{index}" for index in range(100)]})) == []


@pytest.mark.parametrize(
    "body",
    [
        {"fileIds": []},
        {"fileIds": [f"f-{index}" for index in range(101)]},
        # Contados com os repetidos.
        {"fileIds": ["f-1"] * 101},
        {"fileIds": ["f" * 65]},
        {"fileIds": [""]},
        {"fileIds": [1]},
        {"fileIds": "f-1"},
        {},
        {"fileIds": ["f-1"], "purpose": "general"},
    ],
)
def test_CorpoInvalidoRetorna400(api: ContractContext, body: dict[str, Any]) -> None:
    response = api.read_urls(body)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    assert api.read_urls({"fileIds": ["f-1"]}, token=token).status_code == 401


def test_SessaoRestritaPelaTrocaDeSenhaRetorna403(api: ContractContext) -> None:
    response = api.read_urls({"fileIds": ["f-1"]}, token=PASSWORD_CHANGE_TOKEN)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"
