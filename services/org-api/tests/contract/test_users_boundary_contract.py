"""Fronteira com o Servico de Usuarios: o org-api consulta e nao altera dados de usuario.

TASK-ORG-005, ADR-016 e ADR-001: a mutacao de colaboradores pertence ao Servico de Usuarios.
"""

from __future__ import annotations

import pytest
from property_contract_support import ContractContext

from org_api.infrastructure.database import Base
from org_api.main import app

MUTATING_METHODS = ("POST", "PUT", "PATCH", "DELETE")


@pytest.mark.parametrize("method", MUTATING_METHODS)
def test_TentativaDeMutacaoSobLinkedUsersRetorna404Ou405(
    api: ContractContext, method: str
) -> None:
    created = api.create()

    response = api.client.request(
        method,
        f"/api/v1/properties/{created['id']}/linked-users",
        json={"userId": "user-1"},
        headers=api.headers(),
    )

    assert response.status_code in (404, 405)


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/users/user-1/transfer",
        "/api/v1/users/user-1/inactivate",
        "/api/v1/users/user-1",
    ],
)
def test_NaoExisteRotaQueTransfiraOuInativeUsuario(api: ContractContext, path: str) -> None:
    for method in MUTATING_METHODS:
        response = api.client.request(method, path, json={}, headers=api.headers())

        assert response.status_code in (404, 405), (method, path)


# Rotas internas da SPEC-013 (ADR-040): o Servico de Usuarios as chama na transferencia e
# na inativacao para conferir e aplicar o efeito nos responsaveis da propriedade, que sao
# dados deste servico. A lotacao e a situacao do usuario continuam so no Servico de Usuarios.
PROPERTY_MANAGER_USER_CHANGE_ROUTES = frozenset(
    {
        "/api/v1/property-managers/user-changes/check",
        "/api/v1/property-managers/user-changes/{operation_id}",
    }
)


def test_NenhumaRotaDoServicoAlteraLotacaoOuSituacaoDeUsuario() -> None:
    mutating_user_routes = [
        (sorted(route.methods or ()), route.path)
        for route in app.routes
        if hasattr(route, "methods")
        and set(route.methods or ()) & set(MUTATING_METHODS)
        and ("user" in route.path.lower() or "linked" in route.path.lower())
        and route.path not in PROPERTY_MANAGER_USER_CHANGE_ROUTES
    ]

    assert mutating_user_routes == []


def test_BancoDeEstruturaOrganizacionalNaoTemTabelaDeUsuariosNemCopiaDeVinculos() -> None:
    tables = {table.name for table in Base.metadata.sorted_tables}

    assert not {name for name in tables if "user" in name or "link" in name or "collab" in name}

