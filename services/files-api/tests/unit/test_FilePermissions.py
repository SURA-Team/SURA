"""Permissao de criacao por finalidade (SPEC-001; ADR-054, itens 3 e 4)."""

from __future__ import annotations

import pytest

from files_api.domain.file import FilePurpose
from files_api.domain.permissions import (
    FILES_CHAT_ATTACHMENTS_CREATE,
    FILES_CREATE,
    FILES_READ,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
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


def test_CatalogoTemAsTresPermissoesComDescricao() -> None:
    assert set(PERMISSION_CATALOG) == {FILES_CREATE, FILES_READ, FILES_CHAT_ATTACHMENTS_CREATE}
    assert all(PERMISSION_DESCRIPTIONS[code] for code in PERMISSION_CATALOG)
