"""Contrato HTTP do `searchFiles` e criterios da TASK-ARQ-004."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from files_contract_support import (
    CREATE_ONLY_TOKEN,
    INVALID_TOKEN,
    PASSWORD_CHANGE_TOKEN,
    SCOPED_READER_TOKEN,
    UNAVAILABLE_TOKEN,
    UPLOADER_ID,
    UPLOADER_TOKEN,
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


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


def _file(
    api: ContractContext,
    file_id: str,
    name: str | None = "Fachada da unidade Curitiba.jpg",
    *,
    minutes: int = 0,
    status: FileStatus = FileStatus.RELEASED,
    content_type: FileContentType = FileContentType.JPEG,
    purpose: FilePurpose = FilePurpose.GENERAL,
    uploaded_by_id: str = UPLOADER_ID,
) -> None:
    # A liberacao e da quarentena (TASK-ARQ-002); aqui o registro e preparado direto.
    record = FileRecord.create(
        file_id=file_id,
        data=NewFile(content_type=content_type, size_bytes=1000, purpose=purpose, name=name),
        uploaded_by_id=uploaded_by_id,
        now=BASE + timedelta(minutes=minutes),
    )
    api.repository.save(replace(record, status=status))


def _ids(response: Any) -> list[str]:
    assert response.status_code == 200, response.text
    return [item["id"] for item in response.json()["data"]["items"]]


def test_BuscaPorTextoNaoDiferenciaMaiusculas(api: ContractContext) -> None:
    _file(api, "f-1", "Fachada da unidade Curitiba.jpg")
    _file(api, "f-2", "Recepção.png")
    _file(api, "f-3", None)

    assert _ids(api.search(search="FACHADA")) == ["f-1"]
    assert _ids(api.search(search="CEPÇ")) == ["f-2"]


def test_TextoComCaractereCuringaEBuscadoLiteralmente(api: ContractContext) -> None:
    _file(api, "f-1", "relatorio_100%.jpg")
    _file(api, "f-2", "relatorio-1000.jpg")

    assert _ids(api.search(search="_100%")) == ["f-1"]


def test_ItemTemOFormatoDoContrato(api: ContractContext) -> None:
    _file(api, "f-1")

    response = api.search()

    assert response.json() == {
        "success": True,
        "data": {
            "items": [
                {
                    "id": "f-1",
                    "name": "Fachada da unidade Curitiba.jpg",
                    "contentType": "image/jpeg",
                    "purpose": "general",
                    "status": "released",
                    "uploadedById": UPLOADER_ID,
                    "uploadedAt": "2026-10-06T12:00:00Z",
                    "sizeBytes": 1000,
                }
            ],
            "pagination": {"page": 1, "pageSize": 20, "totalItems": 1, "totalPages": 1},
        },
    }


def test_CadaFiltroRestringeOResultado(api: ContractContext) -> None:
    _file(api, "f-1", minutes=0)
    _file(api, "f-2", content_type=FileContentType.PNG, minutes=10)
    _file(api, "f-3", uploaded_by_id="user-20", minutes=20)
    _file(api, "f-4", minutes=30)

    assert _ids(api.search(contentType="image/png")) == ["f-2"]
    assert _ids(api.search(uploadedById="user-20")) == ["f-3"]
    # Inicio inclusivo e fim exclusivo.
    assert _ids(
        api.search(uploadedFrom="2026-10-06T12:10:00Z", uploadedTo="2026-10-06T12:30:00Z")
    ) == ["f-3", "f-2"]


def test_FiltrosSeCombinam(api: ContractContext) -> None:
    _file(api, "f-1", "planta.png", content_type=FileContentType.PNG)
    _file(api, "f-2", "planta.jpg")
    _file(api, "f-3", "fachada.png", content_type=FileContentType.PNG)

    assert _ids(api.search(search="planta", contentType="image/png")) == ["f-1"]


def test_DataComOutroFusoEConvertidaParaUtc(api: ContractContext) -> None:
    _file(api, "f-1", minutes=0)
    _file(api, "f-2", minutes=60)

    # 09:30 em Brasilia (-03:00) e 12:30 em UTC: entre os dois envios.
    assert _ids(api.search(uploadedFrom="2026-10-06T09:30:00-03:00")) == ["f-2"]


@pytest.mark.parametrize("status", [FileStatus.QUARANTINED, FileStatus.REMOVED])
def test_SoArquivosLiberadosSaoDevolvidos(api: ContractContext, status: FileStatus) -> None:
    # Decisao de Eduardo Kipper em 2026-10-21: em verificacao e removido nao aparecem.
    _file(api, "liberado")
    _file(api, "outro", status=status)

    assert _ids(api.search()) == ["liberado"]


def test_FotoDePerfilNuncaEDevolvidaNemParaQuemEnviou(api: ContractContext) -> None:
    _file(api, "geral")
    _file(api, "perfil", purpose=FilePurpose.PROFILE_PHOTO)

    assert _ids(api.search()) == ["geral"]
    assert _ids(api.search(token=UPLOADER_TOKEN)) == ["geral"]


@pytest.mark.parametrize("purpose", [FilePurpose.PROPERTY_PHOTO, FilePurpose.CHAT_ATTACHMENT])
def test_SoABibliotecaEDevolvidaNaBusca(api: ContractContext, purpose: FilePurpose) -> None:
    # SPEC-001: a busca e a biblioteca (`general`); foto e anexo ficam de fora.
    _file(api, "geral")
    _file(api, "outra-finalidade", purpose=purpose)

    assert _ids(api.search()) == ["geral"]
    assert _ids(api.search(token=UPLOADER_TOKEN)) == ["geral"]


def test_OrdenacaoPadraoEPorEnvioMaisRecente(api: ContractContext) -> None:
    _file(api, "antigo", minutes=0)
    _file(api, "recente", minutes=30)
    _file(api, "meio", minutes=10)

    assert _ids(api.search()) == ["recente", "meio", "antigo"]
    assert _ids(api.search(sortOrder="asc")) == ["antigo", "meio", "recente"]


def test_OrdenacaoPorNomeComSemNomePorUltimo(api: ContractContext) -> None:
    _file(api, "f-b", "beta.jpg")
    _file(api, "f-sem", None)
    _file(api, "f-a", "Alfa.jpg")

    assert _ids(api.search(sortBy="name", sortOrder="asc")) == ["f-a", "f-b", "f-sem"]
    assert _ids(api.search(sortBy="name", sortOrder="desc")) == ["f-b", "f-a", "f-sem"]


def test_RespostaInformaAPaginacao(api: ContractContext) -> None:
    for index in range(5):
        _file(api, f"f-{index}", minutes=index)

    response = api.search(page=2, pageSize=2)

    assert _ids(response) == ["f-2", "f-1"]
    assert response.json()["data"]["pagination"] == {
        "page": 2,
        "pageSize": 2,
        "totalItems": 5,
        "totalPages": 3,
    }


def test_PaginaAlemDaUltimaDevolveAUltima(api: ContractContext) -> None:
    for index in range(3):
        _file(api, f"f-{index}", minutes=index)

    response = api.search(page=9, pageSize=2)

    assert _ids(response) == ["f-0"]
    assert response.json()["data"]["pagination"]["page"] == 2


def test_SemResultadosDevolveListaVazia(api: ContractContext) -> None:
    response = api.search(search="inexistente")

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }


@pytest.mark.parametrize(
    "params",
    [{"search": "a" * 256}, {"uploadedById": "u" * 65}],
    ids=["texto-maior-que-o-nome", "responsavel-maior-que-a-coluna"],
)
def test_TextoLongoNaoTemLimiteEDevolveListaVazia(
    api: ContractContext, params: dict[str, Any]
) -> None:
    # O contrato so exige `minLength: 1`: um valor longo e valido e apenas nao encontra nada.
    _file(api, "f-1")

    response = api.search(**params)

    assert response.status_code == 200
    assert response.json()["data"]["items"] == []


@pytest.mark.parametrize(
    "params",
    [
        {"pasta": "x"},
        {"pageSize": 101},
        {"pageSize": 0},
        {"page": 0},
        {"page": 2_147_483_648},
        {"search": ""},
        {"contentType": "application/zip"},
        {"sortBy": "size"},
        {"sortOrder": "up"},
        {"uploadedFrom": "2026-10-06T12:00:00"},
        {"uploadedFrom": "ontem"},
        {"uploadedFrom": "2026-10-06T12:00:00Z", "uploadedTo": "2026-10-06T12:00:00Z"},
        {"uploadedFrom": "2026-10-07T00:00:00Z", "uploadedTo": "2026-10-06T00:00:00Z"},
    ],
    ids=[
        "parametro-desconhecido",
        "pagina-acima-de-100",
        "pagina-vazia",
        "pagina-zero",
        "pagina-acima-do-int32",
        "texto-vazio",
        "tipo-invalido",
        "ordenacao-invalida",
        "sentido-invalido",
        "data-sem-fuso",
        "data-invalida",
        "periodo-vazio",
        "periodo-invertido",
    ],
)
def test_ParametroInvalidoRetorna400(api: ContractContext, params: dict[str, Any]) -> None:
    response = api.search(**params)

    assert response.status_code == 400
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"] == "Um ou mais campos são inválidos."


def test_ParametroInvalidoNaoEcoaOValor(api: ContractContext) -> None:
    response = api.search(contentType="<script>segredo</script>")

    assert response.status_code == 400
    assert "segredo" not in response.text


@pytest.mark.parametrize("token", [CREATE_ONLY_TOKEN, SCOPED_READER_TOKEN])
def test_SemFilesReadIrrestritaRetorna403(api: ContractContext, token: str) -> None:
    _file(api, "f-1")

    response = api.search(token=token)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.read"},
    }


def test_PermissaoVerificadaPelaAuthApiAPartirDoToken(api: ContractContext) -> None:
    api.resolver.calls.clear()

    api.search()

    assert [token for token, _ in api.resolver.calls] == ["token-leitura"]


@pytest.mark.parametrize("token", [None, INVALID_TOKEN])
def test_SemTokenValidoRetorna401(api: ContractContext, token: str | None) -> None:
    response = api.search(token=token)

    assert response.status_code == 401
    assert _error(response)["code"] == "AUTH_ACCESS_TOKEN_FAILED"


def test_SessaoRestritaPelaTrocaDeSenhaRetorna403(api: ContractContext) -> None:
    response = api.search(token=PASSWORD_CHANGE_TOKEN)

    assert response.status_code == 403
    assert _error(response)["code"] == "AUTH_PASSWORD_CHANGE_REQUIRED"


def test_AuthIndisponivelRetorna503(api: ContractContext) -> None:
    response = api.search(token=UNAVAILABLE_TOKEN)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


# SPEC-001 (T078): nome de quem enviou e envio que ficou pela metade.


def test_ItensTrazemONomeDeQuemEnviouComUmaConsultaPorPagina(api: ContractContext) -> None:
    _file(api, "f-1", minutes=0)
    _file(api, "f-2", minutes=1, uploaded_by_id="user-20")
    _file(api, "f-3", minutes=2)
    api.users.names = {UPLOADER_ID: "Ana Prado"}

    items = api.search().json()["data"]["items"]

    assert [(item["id"], item.get("uploadedByName")) for item in items] == [
        ("f-3", "Ana Prado"),
        ("f-2", None),
        ("f-1", "Ana Prado"),
    ]
    assert "uploadedByName" not in items[1]
    assert [ids for ids, _ in api.users.calls] == [(UPLOADER_ID, "user-20")]


def test_SemRespostaDeUsuariosABuscaRespondeSemNomes(api: ContractContext) -> None:
    _file(api, "f-1")

    response = api.search()

    assert _ids(response) == ["f-1"]
    assert "uploadedByName" not in response.text


def test_BuscaVaziaNaoConsultaUsuarios(api: ContractContext) -> None:
    api.search()

    assert api.users.calls == []


def test_EnvioOuVerificacaoPelaMetadeNaoAparece(api: ContractContext) -> None:
    # Aplicativo fechado durante o envio ou a verificacao (`DEC-079` q3, `DEC-011` q1).
    sem_conteudo = api.create().json()["data"]["fileId"]
    sem_resultado = api.created_and_sent()
    api.repository.save(
        replace(api.repository.get_by_id(sem_resultado), scan_requested_at=BASE)
    )
    _file(api, "liberado")

    assert api.repository.get_by_id(sem_conteudo).status is FileStatus.QUARANTINED
    assert _ids(api.search()) == ["liberado"]
    assert _ids(api.search(token=UPLOADER_TOKEN)) == ["liberado"]
