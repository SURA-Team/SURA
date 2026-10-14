from __future__ import annotations

from org_api.domain.permissions import (
    PERMISSION_CATALOG,
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)


def test_CatalogoDeclaraAsPermissoesDePropriedadeSetorESetoresDoTipo() -> None:
    assert PERMISSION_CATALOG == (
        PROPERTIES_READ,
        PROPERTIES_CREATE,
        PROPERTIES_UPDATE,
        SECTORS_READ,
        PROPERTY_TYPES_SECTORS_UPDATE,
        SECTORS_CREATE,
        SECTORS_UPDATE,
    )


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
