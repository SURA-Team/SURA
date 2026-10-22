from __future__ import annotations

import re

from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    PERMISSION_CATALOG,
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)


def test_CatalogoDeclaraAsPermissoesDePropriedadeCargoESetor() -> None:
    assert PERMISSION_CATALOG == (
        PROPERTIES_READ,
        PROPERTIES_CREATE,
        PROPERTIES_UPDATE,
        JOB_TITLES_READ,
        JOB_TITLES_CREATE,
        JOB_TITLES_UPDATE,
        JOB_TITLES_DELETE,
        SECTORS_READ,
        PROPERTY_TYPES_SECTORS_UPDATE,
        SECTORS_CREATE,
        SECTORS_UPDATE,
        SECTOR_JOB_TITLES_UPDATE,
    )


# `PermissionCode` do contrato de Usuarios: exatamente tres partes. Recurso aninhado usa
# nome composto em camelCase, sem quarta parte (TASK-DOC-045).
PERMISSION_CODE = re.compile(r"^[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*\.[a-z][a-zA-Z]*$")


def test_TodoCodigoDoCatalogoTemTresPartes() -> None:
    assert [code for code in PERMISSION_CATALOG if not PERMISSION_CODE.fullmatch(code)] == []


def test_HasUnrestrictedAceitaPermissaoSemEscopo() -> None:
    principal = Principal(user_id="u-1", permissions=(GrantedPermission(PROPERTIES_READ),))

    assert principal.has_unrestricted(PROPERTIES_READ) is True
    assert principal.has_unrestricted(PROPERTIES_CREATE) is False


def test_HasUnrestrictedRecusaPermissaoCondicionalAEscopo() -> None:
    principal = Principal(
        user_id="u-1",
        permissions=(GrantedPermission(PROPERTIES_UPDATE, scope="property"),),
    )

    assert principal.has_unrestricted(PROPERTIES_UPDATE) is False
