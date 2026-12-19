"""Revisao de seguranca das operacoes de pasta (SPEC-002, T122).

- *Fail closed* (ADR-007): com Usuarios e Estrutura fora do ar, nenhuma operacao de pasta
  devolve conteudo, concede ou altera: responde 503, e a lista sai vazia.
- Logs tecnicos (principio V; ADR-054, item 10): sem nome de pessoa, nome de pasta nem
  motivo. O motivo vai so para a auditoria.
"""

from __future__ import annotations

import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from files_contract_support import (
    ADMIN_ID,
    ADMIN_TOKEN,
    MANAGER_ID,
    MANAGER_TOKEN,
    MEMBER_ID,
    ContractContext,
)

from files_api.application.ports.organization_directory import (
    ManagedUnits,
    PropertyInfo,
)
from files_api.application.ports.user_access_directory import OfficialLink, RoleEntry
from files_api.domain.file import (
    FileContentType,
    FilePurpose,
    FileRecord,
    FileStatus,
    NewFile,
)
from files_api.domain.folder import PropertyType
from files_api.main import app

HQ, FIN = "property-headquarters", "sector-finance"
FOLDER_NAME = "Folha de pagamento"
PERSON_NAMES = ("Carla Mendes", "Paulo Lima", "Ana Souza")
GRANT_REASON = "Conferencia do processo trabalhista"
EMERGENCY_REASON = "Investigacao de vazamento"


@pytest.fixture
def org(api: ContractContext) -> ContractContext:
    api.organization.properties = {HQ: PropertyInfo(HQ, "Sede", PropertyType.HEADQUARTERS)}
    api.organization.managed = {MANAGER_ID: ManagedUnits(property_sectors=frozenset({(HQ, FIN)}))}
    api.user_access.links = {MANAGER_ID: OfficialLink(HQ, FIN)}
    api.user_access.roles = {ADMIN_ID: frozenset({"admin"})}
    api.user_access.names = dict(zip((MEMBER_ID, ADMIN_ID, MANAGER_ID), PERSON_NAMES, strict=True))
    api.user_access.role_directory = (RoleEntry("auditoria", "Auditoria"),)
    return api


def _call(api: ContractContext, method: str, path: str, token: str, body: Any = None) -> Any:
    return api.client.request(
        method, f"/api/v1/folders{path}", headers=api.headers(token), json=body
    )


def _in_one_day() -> str:
    return (datetime.now(UTC) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _individual() -> dict[str, Any]:
    return {
        "type": "user",
        "userId": MEMBER_ID,
        "reason": GRANT_REASON,
        "expiresAt": _in_one_day(),
    }


def _by_role() -> dict[str, Any]:
    return {"type": "role", "roleCode": "auditoria"}


def _prepare(api: ContractContext) -> tuple[str, str]:
    folder_id = _call(api, "POST", "", MANAGER_TOKEN, {"name": FOLDER_NAME}).json()["data"]["id"]
    record = FileRecord.create(
        file_id="file-holerite",
        data=NewFile(
            content_type=FileContentType.PDF,
            size_bytes=10,
            purpose=FilePurpose.GENERAL,
            name="holerite.pdf",
            folder_id=folder_id,
        ),
        uploaded_by_id=MANAGER_ID,
        now=datetime.now(UTC),
    )
    api.repository.save(replace(record, status=FileStatus.RELEASED))
    return folder_id, record.file_id


# Toda operacao de pasta do contrato; `test_AsOperacoesDePastaEstaoTodasAqui` confere.
OPERATIONS: dict[str, tuple[str, str, str, Any]] = {
    "createFolder": ("POST", "", MANAGER_TOKEN, lambda: {"name": "Outra"}),
    "getFolder": ("GET", "/{folder}", MANAGER_TOKEN, None),
    "renameFolder": ("PATCH", "/{folder}", MANAGER_TOKEN, lambda: {"name": "Novo nome"}),
    "deleteFolder": ("DELETE", "/{folder}", MANAGER_TOKEN, None),
    "getFolderAccess": ("GET", "/{folder}/grants", MANAGER_TOKEN, None),
    "createFolderGrant": ("POST", "/{folder}/grants", MANAGER_TOKEN, _individual),
    "getFolderGrantOptions": ("GET", "/{folder}/grant-options", MANAGER_TOKEN, None),
    "deleteFolderGrant": ("DELETE", "/{folder}/grants/{grant}", MANAGER_TOKEN, None),
    "openFolderEmergencyAccess": (
        "POST",
        "/{folder}/emergency-accesses",
        ADMIN_TOKEN,
        lambda: {"reason": EMERGENCY_REASON},
    ),
    # Pelo responsavel: quem abriu le o proprio registro sem depender das fontes.
    "getFolderEmergencyAccess": (
        "GET",
        "/{folder}/emergency-accesses/{emergency}",
        MANAGER_TOKEN,
        None,
    ),
    "getFileAccess": ("GET", "/{folder}/files/{file}/access", MANAGER_TOKEN, None),
    "setFileAccessMode": (
        "PUT",
        "/{folder}/files/{file}/access",
        MANAGER_TOKEN,
        lambda: {"mode": "own"},
    ),
    "createFileGrant": ("POST", "/{folder}/files/{file}/access/grants", MANAGER_TOKEN, _by_role),
    "deleteFileGrant": (
        "DELETE",
        "/{folder}/files/{file}/access/grants/{grant}",
        MANAGER_TOKEN,
        None,
    ),
}


def test_AsOperacoesDePastaEstaoTodasAqui() -> None:
    declared = {
        operation["operationId"]
        for path, item in app.openapi()["paths"].items()
        if path.startswith("/api/v1/folders")
        for operation in item.values()
    }

    assert declared == {*OPERATIONS, "listFolders"}


@pytest.mark.parametrize("operation", OPERATIONS)
def test_ComAsFontesForaNenhumaOperacaoAbreNemAltera(org: ContractContext, operation: str) -> None:
    folder_id, file_id = _prepare(org)
    grant = _call(org, "POST", f"/{folder_id}/grants", MANAGER_TOKEN, _individual()).json()["data"]
    opened = _call(
        org,
        "POST",
        f"/{folder_id}/emergency-accesses",
        ADMIN_TOKEN,
        {"reason": EMERGENCY_REASON},
    ).json()["data"]
    before = (
        org.folders.get_folder(folder_id),
        org.folders.list_grants(folder_id=folder_id),
        org.folders.list_grants(file_id=file_id),
        org.folders.list_history(folder_id),
        org.repository.get_by_id(file_id),
        len(org.audit.events),
    )
    org.user_access.down = org.organization.down = True

    method, path, token, body = OPERATIONS[operation]
    path = path.format(folder=folder_id, file=file_id, grant=grant["id"], emergency=opened["id"])
    response = _call(org, method, path, token, body() if body else None)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    after = (
        org.folders.get_folder(folder_id),
        org.folders.list_grants(folder_id=folder_id),
        org.folders.list_grants(file_id=file_id),
        org.folders.list_history(folder_id),
        org.repository.get_by_id(file_id),
        len(org.audit.events),
    )
    assert after == before


def test_ComAsFontesForaAListaSaiVazia(org: ContractContext) -> None:
    _prepare(org)
    org.user_access.down = org.organization.down = True

    data = _call(org, "GET", "", MANAGER_TOKEN).json()["data"]

    assert data["items"] == []
    assert data["canCreateFolder"] is False


def test_LogsTecnicosSemNomeNemMotivo(
    org: ContractContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    records: list[str] = []
    original = logging.Logger.handle

    def handle(self: logging.Logger, record: logging.LogRecord) -> None:
        records.append(record.getMessage())
        original(self, record)

    monkeypatch.setattr(logging.Logger, "handle", handle)

    folder_id, file_id = _prepare(org)
    values = {"folder": folder_id, "file": file_id, "grant": "g", "emergency": "e"}
    reads_first = sorted(OPERATIONS, key=lambda name: name in ("renameFolder", "deleteFolder"))
    for name in reads_first:
        method, path, token, body = OPERATIONS[name]
        _call(org, method, path.format(**values), token, body() if body else None)
        if name == "createFolderGrant":
            # O motivo tambem nao pode vazar num pedido recusado.
            invalid = {**_individual(), "userId": "pessoa-desconhecida"}
            assert _call(org, method, path.format(**values), token, invalid).status_code == 400
    org.search(token=MANAGER_TOKEN)

    technical = "\n".join(records)
    assert '"operation": "createFolderGrant"' in technical
    assert '"operation": "openFolderEmergencyAccess"' in technical
    assert '"operation": "createFileGrant"' in technical
    for private in (*PERSON_NAMES, FOLDER_NAME, "Novo nome", GRANT_REASON, EMERGENCY_REASON):
        assert private not in technical
    # O motivo existe, mas so na auditoria.
    reasons = {event.details.get("reason") for event in org.audit.events}
    assert {GRANT_REASON, EMERGENCY_REASON} <= reasons
