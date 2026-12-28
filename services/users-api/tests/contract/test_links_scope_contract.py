"""Escopo das rotas internas de vinculos (SPEC-020, US1; ADR-007; DEC-016, q3).

`listPropertyUserLinks`, `countPropertyUserLinks`, `countSectorUserLinks` e
`listPropertyJobTitles` com `users.links.read`, que so aceita o escopo `property`. Linhas
de vinculos da tabela de casos de teste da spec, com os perfis SE, PR, SV e AM de
`scope_support`. Cenarios 1, 2, 4, 5 e 7 da US1.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from scope_support import ScopeResolver, seed_scope_users
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_official_link_repository,
    get_permission_resolver,
    get_user_link_repository,
)
from users_api.domain.permissions import LINKS_READ
from users_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_link_repository import (
    PostgresUserLinkRepository,
)
from users_api.main import app

LINKS = "/api/v1/users/links"
COUNTS = "/api/v1/users/link-counts"
SECTOR_COUNTS = "/api/v1/users/sector-link-counts"
JOB_TITLES = "/api/v1/users/property-job-titles"
ALLOWED_P1 = {"SE", "AM", "PR"}


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    seed_scope_users(factory)

    app.dependency_overrides[get_permission_resolver] = lambda: ScopeResolver(LINKS_READ)
    app.dependency_overrides[get_user_link_repository] = (
        lambda: PostgresUserLinkRepository(factory)
    )
    app.dependency_overrides[get_official_link_repository] = (
        lambda: PostgresOfficialLinkRepository(factory)
    )
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _get(client: TestClient, profile: str, path: str, params: list[tuple[str, str]]):
    return client.get(path, params=params, headers={"Authorization": f"Bearer {profile}"})


def _assert(response, allowed: bool) -> None:
    if allowed:
        assert response.status_code == 200
        return
    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": LINKS_READ}


ONLY_P1 = [
    (LINKS, [("propertyId", "property-1")]),
    (COUNTS, [("propertyId", "property-1")]),
    (SECTOR_COUNTS, [("sectorId", "sector-reception"), ("propertyId", "property-1")]),
    (JOB_TITLES, [("propertyId", "property-1")]),
]
WITH_P2 = [
    (LINKS, [("propertyId", "property-2")]),
    (COUNTS, [("propertyId", "property-1"), ("propertyId", "property-2")]),
    (
        SECTOR_COUNTS,
        [("sectorId", "sector-reception"), ("propertyId", "property-1"), ("propertyId", "property-2")],
    ),
    (JOB_TITLES, [("propertyId", "property-1"), ("propertyId", "property-2")]),
]


@pytest.mark.parametrize("profile", ["SE", "AM", "PR", "SV"])
@pytest.mark.parametrize("path, params", ONLY_P1)
def test_PropriaPropriedadeNoAlcance(
    client: TestClient, profile: str, path: str, params: list[tuple[str, str]]
) -> None:
    _assert(_get(client, profile, path, params), profile in ALLOWED_P1)


@pytest.mark.parametrize("profile", ["SE", "AM", "PR", "SV"])
@pytest.mark.parametrize("path, params", WITH_P2)
def test_PropriedadeForaDoAlcanceRecusaOPedidoInteiro(
    client: TestClient, profile: str, path: str, params: list[tuple[str, str]]
) -> None:
    # Sem contagem nem lista parcial (DEC-016, q3).
    _assert(_get(client, profile, path, params), profile in {"SE", "AM"})


def test_ListaDaPropriaPropriedadeComEscopoTrazOsVinculos(client: TestClient) -> None:
    response = _get(client, "PR", LINKS, [("propertyId", "property-1")])

    data = response.json()["data"]
    assert sorted(item["id"] for item in data["items"]) == ["user-p1-cozinha", "user-p1-recepcao"]
    assert data["pagination"]["totalItems"] == 2


def test_ContagemDaPropriaPropriedadeComEscopo(client: TestClient) -> None:
    response = _get(client, "PR", COUNTS, [("propertyId", "property-1")])

    [item] = response.json()["data"]["items"]
    assert item["propertyId"] == "property-1"
    assert item["collaboratorsCount"] == 2


def test_EscopoSectorNaoAlcancaAPropriedadeInteira(client: TestClient) -> None:
    # `users.links.read` so aceita `property`; o `sector` concedido por engano nao alcanca.
    _assert(_get(client, "ST", COUNTS, [("propertyId", "property-1")]), allowed=False)
