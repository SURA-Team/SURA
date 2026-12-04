"""Escopo de `listUsers` e `getUser` (SPEC-020, US1; ADR-007).

Linhas de `listUsers` e `getUser` da tabela de casos de teste da spec
(`specs/020-escopo-de-permissoes/contracts/casos-de-teste-do-escopo.md`), com os perfis
SE, PR, ST, SV e AM de `scope_support`. Cenarios 1 a 7 e 9 da US1.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from scope_support import ScopeResolver, seed_scope_users
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
    get_user_directory,
)
from users_api.application.ports.permission_resolver import (
    PermissionResolutionUnavailableError,
)
from users_api.domain.invitation import LinkNames
from users_api.domain.permissions import USERS_READ, Principal
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.infrastructure.postgres_user_directory import PostgresUserDirectory
from users_api.main import app

PATH = "/api/v1/users"
ALL_ACTIVE = ["user-p1-cozinha", "user-p1-recepcao", "user-p2-recepcao"]


class Structure:
    """`names` de Estrutura: o nome de cada identificador e o proprio identificador."""

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        del access_token, correlation_id
        return LinkNames(
            {item: item for item in property_ids},
            {item: item for item in sector_ids},
            {item: item for item in job_title_ids},
            {},
        )


@dataclass
class UnavailableResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        raise PermissionResolutionUnavailableError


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

    app.dependency_overrides[get_permission_resolver] = lambda: ScopeResolver(USERS_READ)
    app.dependency_overrides[get_user_directory] = lambda: PostgresUserDirectory(factory)
    app.dependency_overrides[get_official_link_repository] = (
        lambda: PostgresOfficialLinkRepository(factory)
    )
    app.dependency_overrides[get_invitation_repository] = (
        lambda: PostgresInvitationRepository(factory)
    )
    app.dependency_overrides[get_structure_directory] = Structure
    app.dependency_overrides[get_audit_trail] = InMemoryAuditTrail
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _get(client: TestClient, profile: str, path: str = PATH, **params: str):
    return client.get(path, params=params, headers={"Authorization": f"Bearer {profile}"})


def _ids(response) -> list[str]:
    return sorted(item["id"] for item in response.json()["data"]["items"])


def _total(response) -> int:
    return response.json()["data"]["pagination"]["totalItems"]


def _assert_forbidden(response) -> None:
    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": USERS_READ}


@pytest.mark.parametrize(
    "profile, expected",
    [
        ("SE", ALL_ACTIVE),
        ("AM", ALL_ACTIVE),
        ("PR", ["user-p1-cozinha", "user-p1-recepcao"]),
        ("ST", ["user-p1-recepcao"]),
    ],
)
def test_ListaSemFiltrosTrazSoOAlcanceComTotalCoerente(
    client: TestClient, profile: str, expected: list[str]
) -> None:
    response = _get(client, profile)

    assert response.status_code == 200
    assert _ids(response) == expected
    assert _total(response) == len(expected)


@pytest.mark.parametrize("profile, expected", [("SE", ["user-inativo"]), ("PR", []), ("ST", [])])
def test_FiltroDeInativosComEscopoDevolveListaVazia(
    client: TestClient, profile: str, expected: list[str]
) -> None:
    response = _get(client, profile, status="inactive")

    assert response.status_code == 200
    assert _ids(response) == expected
    assert _total(response) == len(expected)


@pytest.mark.parametrize(
    "profile, expected", [("SE", ["user-p2-recepcao"]), ("PR", []), ("ST", [])]
)
def test_FiltroForaDoAlcanceDevolveListaVazia(
    client: TestClient, profile: str, expected: list[str]
) -> None:
    # DEC-016, q2: lista vazia, e nao 403.
    response = _get(client, profile, propertyId="property-2")

    assert response.status_code == 200
    assert _ids(response) == expected
    assert _total(response) == len(expected)


@pytest.mark.parametrize("params", [{}, {"status": "inactive"}, {"propertyId": "property-1"}])
def test_ListaComEscopoESemVinculoRetorna403(client: TestClient, params: dict[str, str]) -> None:
    # FR-011: recusa, e nao lista vazia.
    _assert_forbidden(_get(client, "SV", **params))


@pytest.mark.parametrize(
    "user_id, allowed",
    [
        ("user-p1-cozinha", {"SE", "AM", "PR"}),
        ("user-p1-recepcao", {"SE", "AM", "PR", "ST"}),
        ("user-p2-recepcao", {"SE", "AM"}),
        ("user-inativo", {"SE", "AM"}),
    ],
)
@pytest.mark.parametrize("profile", ["SE", "AM", "PR", "ST", "SV"])
def test_DetalheSoNoAlcance(
    client: TestClient, user_id: str, allowed: set[str], profile: str
) -> None:
    response = _get(client, profile, f"{PATH}/{user_id}")

    if profile in allowed:
        assert response.status_code == 200
        assert response.json()["data"]["id"] == user_id
    else:
        _assert_forbidden(response)


@pytest.mark.parametrize("profile", ["PR", "ST", "SV"])
def test_DetalheInexistenteComEscopoRetorna403(client: TestClient, profile: str) -> None:
    # DEC-016, q1: a resposta nao revela se o usuario existe.
    _assert_forbidden(_get(client, profile, f"{PATH}/nao-existe"))


@pytest.mark.parametrize("profile", ["SE", "AM"])
def test_DetalheInexistenteSemEscopoRetorna404(client: TestClient, profile: str) -> None:
    response = _get(client, profile, f"{PATH}/nao-existe")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "USER_NOT_FOUND"


@pytest.mark.parametrize("path", [PATH, f"{PATH}/user-p1-recepcao"])
def test_PermissaoNaoResolvidaRetorna503(client: TestClient, path: str) -> None:
    app.dependency_overrides[get_permission_resolver] = UnavailableResolver

    response = _get(client, "PR", path)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
