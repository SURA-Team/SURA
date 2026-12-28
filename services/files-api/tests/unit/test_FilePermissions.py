"""Permissao de criacao por finalidade (SPEC-001; ADR-054, itens 3 e 4)."""

from __future__ import annotations

import pytest

from files_api.domain.file import FilePurpose
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_FOLDERS_READ_ALL,
    FILES_READ,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
    PERMISSIONS_EXCLUDED_FROM_ADMIN,
    create_permission_for,
)


def test_AnexoDoChatExigeAPermissaoPropria() -> None:
    assert FILES_CHAT_ATTACHMENTS_CREATE == "files.chatAttachments.create"
    assert create_permission_for(FilePurpose.CHAT_ATTACHMENT) == FILES_CHAT_ATTACHMENTS_CREATE


@pytest.mark.parametrize(
    "purpose",
    [FilePurpose.GENERAL, FilePurpose.PROFILE_PHOTO, FilePurpose.PROPERTY_PHOTO],
)
def test_DemaisFinalidadesExigemFilesCreate(purpose: FilePurpose) -> None:
    assert create_permission_for(purpose) == FILES_CREATE


def test_CatalogoTemAsQuatroPermissoesComDescricao() -> None:
    assert set(PERMISSION_CATALOG) == {
        FILES_CREATE,
        FILES_READ,
        FILES_CHAT_ATTACHMENTS_CREATE,
        FILES_FOLDERS_READ_ALL,
    }
    assert all(PERMISSION_DESCRIPTIONS[code] for code in PERMISSION_CATALOG)


def test_PermissaoDaDiretoriaNaoVemNoAcessoImplicitoDoAdmin() -> None:
    # SPEC-002, FR-004 e US4-c2: o `admin` nao recebe `files.folders.readAll` (ADR-054, item 5).
    assert FILES_FOLDERS_READ_ALL == "files.folders.readAll"
    assert PERMISSIONS_EXCLUDED_FROM_ADMIN == frozenset({FILES_FOLDERS_READ_ALL})
