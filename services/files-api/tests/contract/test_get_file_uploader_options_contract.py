"""Contrato HTTP do `getFileUploaderOptions` (SPEC-001, FR-020; T079). Cobre US5-c2."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from files_contract_support import (
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    SCOPED_READER_TOKEN,
    ContractContext,
)

from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)

BASE = datetime(2026, 10, 6, 12, 0, tzinfo=UTC)


def _file(
    api: ContractContext,
    uploaded_by_id: str,
    *,
    minutes: int = 0,
    status: FileStatus = FileStatus.RELEASED,
    purpose: FilePurpose = FilePurpose.GENERAL,
) -> None:
    record = FileRecord.create(
        file_id=f"{uploaded_by_id}-{purpose.value}-{minutes}",
        data=NewFile(FileContentType.JPEG, 1000, purpose, name="foto.jpg"),
        uploaded_by_id=uploaded_by_id,
        now=BASE + timedelta(minutes=minutes),
    )
    api.repository.save(replace(record, status=status))


def _ids(response: Any) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]


def test_UmaOpcaoPorPessoaDoEnvioMaisRecenteParaOMaisAntigoComONome(api: ContractContext) -> None:
    _file(api, "user-10", minutes=0)
    _file(api, "user-12", minutes=10)
    _file(api, "user-10", minutes=20)
    # `user-12` nao tem nome: o item vem so com `id`.
    api.users.names = {"user-10": "Ana Prado"}

    response = api.uploaders()

    assert response.status_code == 200
    assert response.json() == {
        "success": True,
        "data": {
            "items": [{"id": "user-10", "name": "Ana Prado"}, {"id": "user-12"}],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 2, "totalPages": 1},
        },
    }
    assert [ids for ids, _ in api.users.calls] == [("user-10", "user-12")]


def test_SoQuemEnviouArquivoQueABuscaDevolveria(api: ContractContext) -> None:
    _file(api, "biblioteca")
    _file(api, "em-verificacao", status=FileStatus.QUARANTINED)
    _file(api, "removido", status=FileStatus.REMOVED)
    for purpose in (
        FilePurpose.PROFILE_PHOTO,
        FilePurpose.PROPERTY_PHOTO,
        FilePurpose.CHAT_ATTACHMENT,
    ):
        _file(api, f"so-{purpose.value}", purpose=purpose)

    assert _ids(api.uploaders()) == ["biblioteca"]


def test_PaginaComOsNomesSoDaPagina(api: ContractContext) -> None:
    for index in range(5):
        _file(api, f"user-{index}", minutes=index)

    response = api.uploaders(page=2, pageSize=2)

    assert _ids(response) == ["user-2", "user-1"]
    assert response.json()["data"]["pagination"] == {
        "page": 2,
        "pageSize": 2,
        "totalItems": 5,
        "totalPages": 3,
    }
    assert [ids for ids, _ in api.users.calls] == [("user-2", "user-1")]


def test_PaginaPadraoDe20EAlemDaUltimaDevolveAUltima(api: ContractContext) -> None:
    for index in range(21):
        _file(api, f"user-{index:02}", minutes=index)

    assert len(_ids(api.uploaders())) == 20
    last = api.uploaders(page=9)
    assert _ids(last) == ["user-00"]
    assert last.json()["data"]["pagination"]["page"] == 2


def test_SemArquivosAListaVemVaziaSemConsultarUsuarios(api: ContractContext) -> None:
    response = api.uploaders()

    assert response.json()["data"]["items"] == []
    assert api.users.calls == []


@pytest.mark.parametrize(
    "params", [{"page": 0}, {"pageSize": 0}, {"pageSize": 101}, {"search": "ana"}]
)
def test_ParametroInvalidoOuDesconhecidoRetorna400(
    api: ContractContext, params: dict[str, Any]
) -> None:
    response = api.uploaders(**params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("token", [CREATE_ONLY_TOKEN, SCOPED_READER_TOKEN])
def test_SemFilesReadIrrestritaRetorna403(api: ContractContext, token: str) -> None:
    response = api.uploaders(token=token)

    assert response.status_code == 403
    assert response.json()["error"]["details"] == {"requiredPermission": "files.files.read"}
    assert api.users.calls == []


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    assert api.uploaders(token=token).status_code == 401
