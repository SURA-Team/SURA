from __future__ import annotations

import pytest

from org_api.application.ports.collaborator_counter import (
    CollaboratorCountUnavailableError,
)
from org_api.domain.permissions import (
    PERMISSION_CATALOG,
    PROPERTIES_CREATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    SECTORS_CREATE,
    SECTORS_READ,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.clients import UnavailableCollaboratorCounter


def test_CatalogoDeclaraAsPermissoesDasOperacoesDePropriedade() -> None:
    assert PERMISSION_CATALOG == (
        PROPERTIES_READ,
        PROPERTIES_CREATE,
        PROPERTIES_UPDATE,
        SECTORS_READ,
        SECTORS_CREATE,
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


def test_UnavailableCollaboratorCounterSempreInformaIndisponibilidade() -> None:
    with pytest.raises(CollaboratorCountUnavailableError):
        UnavailableCollaboratorCounter().count_active_collaborators("p-1")
