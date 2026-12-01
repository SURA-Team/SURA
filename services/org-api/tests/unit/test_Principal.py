from __future__ import annotations

import re

from org_api.domain.permissions import (
    HISTORY_READ,
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    PERMISSION_CATALOG,
    PERMISSION_DESCRIPTIONS,
    PROPERTIES_CREATE,
    PROPERTIES_MANAGE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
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
        PROPERTIES_MANAGE,
        # Declaradas pela SPEC-020 (D9): ADR-036 e ADR-035.
        PROPERTY_SECTOR_MANAGERS_UPDATE,
        HISTORY_READ,
    )


def test_CatalogoDeclaraManageParaElegibilidadeDeResponsavel() -> None:
    # TASK-ORG-020, D2.
    assert PROPERTIES_MANAGE == "structures.properties.manage"
    assert PROPERTIES_MANAGE in PERMISSION_CATALOG


def test_TodaPermissaoDoCatalogoTemDescricao() -> None:
    assert set(PERMISSION_DESCRIPTIONS) == set(PERMISSION_CATALOG)
    assert all(description.strip() for description in PERMISSION_DESCRIPTIONS.values())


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


def test_ScopesOfDevolveOsEscoposConcedidos() -> None:
    # SPEC-020: `None` e a concessao sem escopo; os perfis diferentes se somam.
    principal = Principal(
        user_id="u-1",
        permissions=(
            GrantedPermission(PROPERTIES_READ, scope="property"),
            GrantedPermission(PROPERTIES_READ),
            GrantedPermission(PROPERTIES_UPDATE),
        ),
    )

    assert principal.scopes_of(PROPERTIES_READ) == frozenset({"property", None})
    assert principal.scopes_of(PROPERTIES_UPDATE) == frozenset({None})
    assert principal.scopes_of(PROPERTIES_CREATE) == frozenset()
