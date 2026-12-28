"""Contrato das operacoes de pasta (SPEC-002, T034, T015 e T036; ADR-054 e ADR-019).

Confere as respostas de `listFolders`, `createFolder`, `getFolder`, `renameFolder`,
`deleteFolder`, das concessoes, das opcoes, da emergencia e do acesso do arquivo contra
o contrato de Arquivos, e os codigos novos de erro.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from files_contract_support import (
    ADMIN_ID,
    ADMIN_TOKEN,
    DIRECTOR_TOKEN,
    MANAGER_ID,
    MANAGER_TOKEN,
    MEMBER_ID,
    MEMBER_TOKEN,
    READER_TOKEN,
    ContractContext,
)

from files_api.application.ports.organization_directory import (
    DirectoryProperty,
    DirectorySector,
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import OfficialLink, RoleEntry
from files_api.domain.file import FileStatus
from files_api.domain.folder import PropertyType

HQ, HOTEL, FIN, HR = "property-headquarters", "property-hotel", "sector-finance", "sector-hr"
FOLDER_FIELDS = {"id", "name", "ownerUnit", "createdById", "createdAt", "updatedAt", "viewerAccess"}


@pytest.fixture
def org(api: ContractContext) -> ContractContext:
    """Sede com Financeiro e RH; o responsavel e do Financeiro, o colaborador do RH."""

    api.organization.properties = {
        HQ: PropertyInfo(HQ, "Sede Curitiba", PropertyType.HEADQUARTERS),
        HOTEL: PropertyInfo(HOTEL, "Hotel Centro", PropertyType.HOTEL),
    }
    api.organization.directory = (
        DirectoryProperty(
            HQ,
            "Sede Curitiba",
            PropertyType.HEADQUARTERS,
            (DirectorySector(FIN, "Financeiro"), DirectorySector(HR, "Recursos Humanos")),
        ),
        DirectoryProperty(HOTEL, "Hotel Centro", PropertyType.HOTEL),
    )
    api.organization.managed = {MANAGER_ID: ManagedUnits(property_sectors=frozenset({(HQ, FIN)}))}
    api.user_access.links = {MANAGER_ID: OfficialLink(HQ, FIN), MEMBER_ID: OfficialLink(HQ, HR)}
    api.user_access.roles = {ADMIN_ID: frozenset({"admin"}), MEMBER_ID: frozenset({"auditoria"})}
    api.user_access.names = {MEMBER_ID: "Carla Mendes", ADMIN_ID: "Paulo Lima"}
    api.user_access.role_directory = (RoleEntry("auditoria", "Auditoria"),)
    return api


def _call(api: ContractContext, method: str, path: str, token: str, **kwargs: Any) -> Any:
    return api.client.request(
        method, f"/api/v1/folders{path}", headers=api.headers(token), **kwargs
    )


def _create(api: ContractContext, name: str = "Contratos", token: str = MANAGER_TOKEN, **body: Any):
    return _call(api, "POST", "", token, json={"name": name, **body})


def _error(response: Any) -> dict[str, Any]:
    body = response.json()
    assert body["success"] is False
    return body["error"]


# --- listFolders, createFolder, getFolder (US1) ---


def test_ResponsavelCriaPastaDoSetorNaSede(org: ContractContext) -> None:
    response = _create(org)

    assert response.status_code == 201
    folder = response.json()["data"]
    assert set(folder) == FOLDER_FIELDS
    assert folder["name"] == "Contratos"
    assert folder["ownerUnit"] == {
        "propertyId": HQ,
        "propertyName": "Sede Curitiba",
        "sectorId": FIN,
        "sectorName": "Financeiro",
    }
    assert folder["createdById"] == MANAGER_ID
    assert folder["viewerAccess"] == {"canManageAccess": True}
    # Historico na mesma transacao e "Alteracoes de cadastro" (FR-016).
    assert [e.action.value for e in org.folders.list_history(folder["id"])] == ["folderCreated"]
    assert [e.category.value for e in org.audit.events] == ["registration_changes"]
    # Nenhuma concessao automatica (US1-c1).
    assert org.folders.list_grants(folder_id=folder["id"]) == ()


def test_SubpastaFicaComAUnidadeDonaDaPastaMae(org: ContractContext) -> None:
    parent = _create(org).json()["data"]

    child = _create(org, "Notas", parentId=parent["id"]).json()["data"]

    assert child["parentId"] == parent["id"]
    assert child["ownerUnit"]["sectorId"] == FIN


def test_ListaComCanCreateFolderEPaginacao(org: ContractContext) -> None:
    _create(org, "b-Pasta")
    _create(org, "A-Pasta")

    manager = _call(org, "GET", "", MANAGER_TOKEN).json()["data"]
    member = _call(org, "GET", "", MEMBER_TOKEN).json()["data"]

    assert [item["name"] for item in manager["items"]] == ["A-Pasta", "b-Pasta"]
    assert manager["canCreateFolder"] is True
    assert manager["pagination"] == {"page": 1, "pageSize": 20, "totalItems": 2, "totalPages": 1}
    # Sem acesso, a pasta nao e listada nem contada (FR-013); sem ser responsavel, nao
    # cria (US1-c10).
    assert member == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
        "canCreateFolder": False,
    }


def test_DiretoriaVeTodasAsPastas(org: ContractContext) -> None:
    _create(org)

    data = _call(org, "GET", "", DIRECTOR_TOKEN).json()["data"]

    assert [item["name"] for item in data["items"]] == ["Contratos"]
    assert data["items"][0]["viewerAccess"]["canManageAccess"] is False


def test_ColaboradorSemSerResponsavelNaoCria(org: ContractContext) -> None:
    error = _error(response := _create(org, token=MEMBER_TOKEN))

    assert response.status_code == 403
    assert error["code"] == "FOLDER_ACCESS_DENIED"
    # Sem `requiredPermission` (ADR-019, segunda excecao do "Detalhe do 403").
    assert error["details"] == {"reason": "unitManager"}


def test_SemVinculoOficialNaoCriaNaRaiz(org: ContractContext) -> None:
    org.user_access.links.pop(MANAGER_ID)

    response = _create(org)

    assert response.status_code == 403
    assert _error(response)["details"] == {"reason": "ownerUnit"}


def test_SemPermissaoDeEnvioRecebeForbidden(org: ContractContext) -> None:
    response = _create(org, token=READER_TOKEN)

    assert response.status_code == 403
    assert _error(response) == {
        "code": "FORBIDDEN",
        "message": "Você não tem permissão para esta ação.",
        "details": {"requiredPermission": "files.files.create"},
    }


@pytest.mark.parametrize("name", ["CONTRATOS", " contratos "])
def test_NomeRepetidoNoMesmoNivelResponde409(org: ContractContext, name: str) -> None:
    _create(org)

    response = _create(org, name)

    assert response.status_code == 409
    assert _error(response) == {
        "code": "FOLDER_NAME_ALREADY_EXISTS",
        "message": "Já existe uma pasta com esse nome aqui.",
        "details": {"field": "name"},
    }


@pytest.mark.parametrize(
    ("body", "field"),
    [({"name": "   "}, "name"), ({"name": "a\u0007b"}, "name"), ({"name": "x", "parentId": "nao-existe"}, "parentId"), ({"name": "x", "extra": 1}, "extra")],
)
def test_CorpoInvalidoResponde400(org: ContractContext, body: dict, field: str) -> None:
    response = _call(org, "POST", "", MANAGER_TOKEN, json=body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


def test_EstruturaForaDoArResponde503(org: ContractContext) -> None:
    org.organization.down = True

    response = _create(org)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_PastaSemAcessoEInexistente(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    denied = _call(org, "GET", f"/{folder_id}", MEMBER_TOKEN)
    missing = _call(org, "GET", "/nao-existe", MEMBER_TOKEN)

    assert denied.status_code == 403
    assert _error(denied) == {
        "code": "FOLDER_ACCESS_DENIED",
        "message": "Você não tem acesso a esta pasta.",
        "details": {"reason": "folderAccess"},
    }
    assert missing.status_code == 404
    assert _error(missing) == {"code": "FOLDER_NOT_FOUND", "message": "Pasta não encontrada.", "details": {}}


def test_NegacaoQueDependiaDeFonteForaResponde503(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    org.organization.down = True

    response = _call(org, "GET", f"/{folder_id}", MEMBER_TOKEN)

    assert response.status_code == 503


def test_SubpastaCompartilhadaSemAPastaMaeApareceNoInicio(org: ContractContext) -> None:
    parent = _create(org).json()["data"]
    child = _create(org, "Notas", parentId=parent["id"]).json()["data"]
    _call(
        org, "POST", f"/{child['id']}/grants", MANAGER_TOKEN,
        json={"type": "role", "roleCode": "auditoria"},
    )

    items = _call(org, "GET", "", MEMBER_TOKEN).json()["data"]["items"]

    assert [item["id"] for item in items] == [child["id"]]
    assert items[0]["sharedWithoutParent"] is True
    assert "parentId" not in items[0]
    assert items[0]["ownerUnit"]["sectorName"] == "Financeiro"
    # A pasta-mae nao e alcancada pela concessao da subpasta (FR-009).
    assert _call(org, "GET", f"/{parent['id']}", MEMBER_TOKEN).status_code == 403


# --- renameFolder e deleteFolder ---


def test_RenomeiaEGravaOHistorico(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    renamed = _call(org, "PATCH", f"/{folder_id}", MANAGER_TOKEN, json={"name": "Contratos 2027"})
    same = _call(org, "PATCH", f"/{folder_id}", MANAGER_TOKEN, json={"name": "Contratos 2027"})

    assert renamed.status_code == 200 and same.status_code == 200
    assert renamed.json()["data"]["name"] == "Contratos 2027"
    history = org.folders.list_history(folder_id)
    assert [entry.action.value for entry in history] == ["folderCreated", "folderRenamed"]
    assert history[1].details == {"previousName": "Contratos", "name": "Contratos 2027"}


def test_ExcluiSoAPastaVazia(org: ContractContext) -> None:
    parent = _create(org).json()["data"]["id"]
    child = _create(org, "Notas", parentId=parent).json()["data"]["id"]

    blocked = _call(org, "DELETE", f"/{parent}", MANAGER_TOKEN)
    assert blocked.status_code == 409
    assert _error(blocked) == {
        "code": "FOLDER_NOT_EMPTY",
        "message": "Esvazie a pasta antes de excluí-la.",
        "details": {"hasFiles": False, "hasSubfolders": True},
    }

    assert _call(org, "DELETE", f"/{child}", MANAGER_TOKEN).status_code == 204
    assert _call(org, "DELETE", f"/{parent}", MANAGER_TOKEN).status_code == 204
    assert _call(org, "GET", f"/{parent}", MANAGER_TOKEN).status_code == 404


def test_PastaComArquivoNaoEExcluida(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    org.create(token=MANAGER_TOKEN, folderId=folder_id)

    response = _call(org, "DELETE", f"/{folder_id}", MANAGER_TOKEN)

    assert response.status_code == 409
    assert _error(response)["details"] == {"hasFiles": True, "hasSubfolders": False}


# --- Concessoes (US2 e US3) ---


def test_ConcedeConsultaERetiraPorPerfil(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    created = _call(
        org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN,
        json={"type": "role", "roleCode": "auditoria"},
    )
    repeated = _call(
        org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN,
        json={"type": "role", "roleCode": "auditoria"},
    )

    assert created.status_code == 201
    grant = created.json()["data"]
    assert set(grant) == {"id", "type", "roleCode", "roleName", "grantedById", "grantedAt"}
    assert grant["roleName"] == "Auditoria"
    assert repeated.status_code == 409
    assert _error(repeated) == {
        "code": "ACCESS_GRANT_ALREADY_EXISTS",
        "message": "Esse acesso já foi concedido.",
        "details": {},
    }

    # Quem tem o perfil passa a acessar e ve a lista, sem gerir (ARQ 02.21).
    access = _call(org, "GET", f"/{folder_id}/grants", MEMBER_TOKEN).json()["data"]
    assert access["canManageAccess"] is False
    assert access["ownerUnit"]["propertyName"] == "Sede Curitiba"
    assert [item["id"] for item in access["grants"]] == [grant["id"]]

    assert _call(org, "DELETE", f"/{folder_id}/grants/{grant['id']}", MANAGER_TOKEN).status_code == 204
    assert _call(org, "DELETE", f"/{folder_id}/grants/{grant['id']}", MANAGER_TOKEN).status_code == 204
    assert _call(org, "GET", f"/{folder_id}", MEMBER_TOKEN).status_code == 403
    assert [e.action.value for e in org.folders.list_history(folder_id)] == [
        "folderCreated",
        "grantCreated",
        "grantRevoked",
    ]


def test_ConcessaoIndividualVaiSoParaAuditoriaExcepcional(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    expires = (datetime.now(UTC) + timedelta(days=30)).replace(microsecond=0)

    response = _call(
        org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN,
        json={
            "type": "user",
            "userId": MEMBER_ID,
            "reason": "Auditoria externa",
            "expiresAt": expires.isoformat(),
        },
    )

    assert response.status_code == 201
    grant = response.json()["data"]
    assert grant["userName"] == "Carla Mendes"
    assert grant["expired"] is False
    assert grant["reason"] == "Auditoria externa"
    assert org.audit.events[-1].category.value == "exceptional_file_access"
    assert org.audit.events[-1].details["reason"] == "Auditoria externa"
    assert [e.action.value for e in org.folders.list_history(folder_id)] == ["folderCreated"]
    assert _call(org, "GET", f"/{folder_id}", MEMBER_TOKEN).status_code == 200


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({"type": "role", "roleCode": "admin"}, "roleCode"),
        ({"type": "role"}, "roleCode"),
        ({"type": "role", "roleCode": "auditoria", "userId": "x"}, "userId"),
        ({"type": "property", "propertyId": "nao-existe"}, "propertyId"),
        ({"type": "user", "userId": "user-member", "reason": "x", "expiresAt": "2020-01-01T00:00:00Z"}, "expiresAt"),
        ({"type": "user", "userId": "desconhecido", "reason": "x", "expiresAt": "2099-01-01T00:00:00Z"}, "userId"),
    ],
)
def test_ConcessaoInvalidaResponde400(org: ContractContext, body: dict, field: str) -> None:
    folder_id = _create(org).json()["data"]["id"]

    response = _call(org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN, json=body)

    assert response.status_code == 400
    assert _error(response)["details"] == {"field": field}


def test_SoResponsavelConcedeEVeAsOpcoes(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    _call(org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN, json={"type": "role", "roleCode": "auditoria"})

    for method, path, body in [
        ("POST", f"/{folder_id}/grants", {"type": "role", "roleCode": "auditoria"}),
        ("GET", f"/{folder_id}/grant-options", None),
    ]:
        response = _call(org, method, path, MEMBER_TOKEN, json=body)
        assert response.status_code == 403
        assert _error(response)["details"] == {"reason": "unitManager"}


def test_OpcoesDaConcessaoComPerfisEUnidades(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    data = _call(org, "GET", f"/{folder_id}/grant-options", MANAGER_TOKEN).json()["data"]

    assert data == {
        "roles": [{"roleCode": "auditoria", "roleName": "Auditoria"}],
        "properties": [
            {"propertyId": HOTEL, "propertyName": "Hotel Centro", "type": "hotel", "sectors": []},
            {
                "propertyId": HQ,
                "propertyName": "Sede Curitiba",
                "type": "headquarters",
                "sectors": [
                    {"sectorId": FIN, "sectorName": "Financeiro"},
                    {"sectorId": HR, "sectorName": "Recursos Humanos"},
                ],
            },
        ],
    }
    org.user_access.down = True
    assert _call(org, "GET", f"/{folder_id}/grant-options", MANAGER_TOKEN).status_code == 503


# --- Emergencia (US5) ---


def test_AdminAbreEmergenciaUmaVezEPassaAAcessar(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    assert _call(org, "GET", f"/{folder_id}", ADMIN_TOKEN).status_code == 403

    opened = _call(
        org, "POST", f"/{folder_id}/emergency-accesses", ADMIN_TOKEN,
        json={"reason": "Arquivo corrompido"},
    )
    again = _call(
        org, "POST", f"/{folder_id}/emergency-accesses", ADMIN_TOKEN,
        json={"reason": "De novo"},
    )

    assert opened.status_code == 201
    access = opened.json()["data"]
    assert set(access) == {
        "id", "folderId", "openedById", "openedByName", "reason", "openedAt", "expiresAt", "active",
    }
    assert access["active"] is True and access["openedByName"] == "Paulo Lima"
    assert again.status_code == 409
    assert _error(again)["code"] == "EMERGENCY_ACCESS_ALREADY_OPEN"
    assert _error(again)["details"] == {"emergencyAccessId": access["id"]}

    folder = _call(org, "GET", f"/{folder_id}", ADMIN_TOKEN).json()["data"]
    assert folder["viewerAccess"]["emergencyAccess"]["id"] == access["id"]
    assert org.audit.events[-1].category.value == "exceptional_file_access"

    by_manager = _call(org, "GET", f"/{folder_id}/emergency-accesses/{access['id']}", MANAGER_TOKEN)
    by_member = _call(org, "GET", f"/{folder_id}/emergency-accesses/{access['id']}", MEMBER_TOKEN)
    missing = _call(org, "GET", f"/{folder_id}/emergency-accesses/nao-existe", MANAGER_TOKEN)
    assert by_manager.status_code == 200
    assert by_member.status_code == 403 and _error(by_member)["details"] == {"reason": "unitManager"}
    assert missing.status_code == 404
    assert _error(missing) == {
        "code": "EMERGENCY_ACCESS_NOT_FOUND",
        "message": "Acesso de emergência não encontrado.",
        "details": {},
    }


def test_SoOAdminAbreEmergenciaEComMotivo(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    member = _call(org, "POST", f"/{folder_id}/emergency-accesses", MEMBER_TOKEN, json={"reason": "x"})
    no_reason = _call(org, "POST", f"/{folder_id}/emergency-accesses", ADMIN_TOKEN, json={"reason": "  "})

    assert member.status_code == 403 and _error(member)["details"] == {"reason": "adminOnly"}
    assert no_reason.status_code == 400 and _error(no_reason)["details"] == {"field": "reason"}


# --- Arquivos da pasta: createFile, getFile, searchFiles (T036) ---


def _released_in(org: ContractContext, folder_id: str) -> str:
    file_id = org.create(token=MANAGER_TOKEN, folderId=folder_id).json()["data"]["fileId"]
    record = org.repository.get_by_id(file_id)
    org.repository.save(replace(record, status=FileStatus.RELEASED))
    return file_id


def test_ArquivoNasceNaPastaESegueOAcessoDela(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    file_id = _released_in(org, folder_id)

    own = org.get_file(file_id, token=MANAGER_TOKEN).json()["data"]
    denied = org.get_file(file_id, token=MEMBER_TOKEN)
    preview = org.preview_url(file_id, token=MEMBER_TOKEN)

    assert own["folderId"] == folder_id and own["accessMode"] == "folder"
    assert denied.status_code == 403 and _error(denied)["details"] == {"reason": "folderAccess"}
    assert preview.status_code == 403


def test_EnvioNaPastaExigeAcessoEFinalidadeGeral(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]

    member = org.create(token=MEMBER_TOKEN, folderId=folder_id)
    photo = org.create(token=MANAGER_TOKEN, folderId=folder_id, purpose="propertyPhoto")
    missing = org.create(token=MANAGER_TOKEN, folderId="nao-existe")

    assert member.status_code == 403 and _error(member)["code"] == "FOLDER_ACCESS_DENIED"
    assert photo.status_code == 400 and _error(photo)["details"] == {"field": "folderId"}
    assert missing.status_code == 400 and _error(missing)["details"] == {"field": "folderId"}


def test_BuscaRespeitaAPastaEOsFiltrosNovos(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    in_folder = _released_in(org, folder_id)
    loose = org.create(token=MANAGER_TOKEN).json()["data"]["fileId"]
    org.repository.save(replace(org.repository.get_by_id(loose), status=FileStatus.RELEASED))

    def ids(token: str, **params: Any) -> list[str]:
        return [item["id"] for item in org.search(token=token, **params).json()["data"]["items"]]

    assert sorted(ids(MANAGER_TOKEN)) == sorted([in_folder, loose])
    assert ids(MEMBER_TOKEN) == [loose]
    assert ids(MANAGER_TOKEN, withoutFolder="true") == [loose]
    assert ids(MANAGER_TOKEN, folderId=folder_id) == [in_folder]

    both = org.search(token=MANAGER_TOKEN, folderId=folder_id, withoutFolder="true")
    denied = org.search(token=MEMBER_TOKEN, folderId=folder_id)
    missing = org.search(token=MANAGER_TOKEN, folderId="nao-existe")
    assert both.status_code == 400 and _error(both)["code"] == "VALIDATION_ERROR"
    assert denied.status_code == 403 and _error(denied)["code"] == "FOLDER_ACCESS_DENIED"
    assert missing.status_code == 404 and _error(missing)["code"] == "FOLDER_NOT_FOUND"


# --- Acesso proprio do arquivo (M3) ---


def test_ArquivoComAcessoProprioCopiaAsConcessoesDaPasta(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    _call(org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN, json={"type": "role", "roleCode": "auditoria"})
    file_id = _released_in(org, folder_id)
    path = f"/{folder_id}/files/{file_id}/access"

    before = _call(org, "GET", path, MANAGER_TOKEN).json()["data"]
    blocked = _call(org, "POST", f"{path}/grants", MANAGER_TOKEN, json={"type": "role", "roleCode": "x"})
    changed = _call(org, "PUT", path, MANAGER_TOKEN, json={"mode": "own"})

    assert before == {
        "fileId": file_id, "folderId": folder_id, "mode": "folder", "canManageAccess": True, "grants": [],
    }
    assert blocked.status_code == 400 and _error(blocked)["details"] == {"field": "mode"}
    data = changed.json()["data"]
    assert data["mode"] == "own"
    assert [grant["roleCode"] for grant in data["grants"]] == ["auditoria"]

    # Retirada a copia, quem tinha o perfil perde o arquivo, mas nao a pasta.
    grant_id = data["grants"][0]["id"]
    assert _call(org, "DELETE", f"{path}/grants/{grant_id}", MANAGER_TOKEN).status_code == 204
    assert org.get_file(file_id, token=MEMBER_TOKEN).status_code == 403
    assert _call(org, "GET", f"/{folder_id}", MEMBER_TOKEN).status_code == 200

    back = _call(org, "PUT", path, MANAGER_TOKEN, json={"mode": "folder"}).json()["data"]
    assert back["mode"] == "folder" and back["grants"] == []
    assert org.get_file(file_id, token=MEMBER_TOKEN).status_code == 200
    assert _call(org, "GET", path, MEMBER_TOKEN).json()["data"]["canManageAccess"] is False


def test_ArquivoForaDaPastaDoCaminhoResponde404(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    loose = org.create(token=MANAGER_TOKEN).json()["data"]["fileId"]

    response = _call(org, "GET", f"/{folder_id}/files/{loose}/access", MANAGER_TOKEN)

    assert response.status_code == 404
    assert _error(response)["code"] == "FILE_NOT_FOUND"


# --- Nomes das pastas da raiz ao admin (FR-024; plano, D5) ---


def test_US5c7_AdminListaONomeDasPastasDaRaizTrancadas(org: ContractContext) -> None:
    folder_id = _create(org).json()["data"]["id"]
    _create(org, "Notas", parentId=folder_id)

    response = _call(org, "GET", "", ADMIN_TOKEN)

    assert response.status_code == 200
    items = response.json()["data"]["items"]
    assert [(item["name"], item["contentLocked"]) for item in items] == [("Contratos", True)]
    assert set(items[0]) == FOLDER_FIELDS | {"contentLocked"}
    assert _call(org, "GET", f"/{folder_id}", ADMIN_TOKEN).status_code == 403
    member = _call(org, "GET", "", MEMBER_TOKEN)
    assert member.json()["data"]["items"] == []
