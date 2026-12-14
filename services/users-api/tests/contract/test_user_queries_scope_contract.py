"""Escopo de `listUsers` e `getUser` (SPEC-020, US1; ADR-007).

Linhas de `listUsers` e `getUser` da tabela de casos de teste da spec
(`specs/020-escopo-de-permissoes/contracts/casos-de-teste-do-escopo.md`), com os perfis
SE, PR, ST, SV e AM de `scope_support`. Cenarios 1 a 7 e 9 da US1.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from scope_support import REQUESTER_ID, ScopeResolver, seed_scope_users
from sqlalchemy.orm import Session, sessionmaker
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
from users_api.domain.permissions import (
    PERSONAL_DATA_READ,
    USERS_READ,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    RoleModel,
    UserModel,
    UserOfficialLinkModel,
    UserRoleModel,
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
def factory() -> sessionmaker[Session]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    seed_scope_users(factory)
    return factory


@pytest.fixture
def client(factory: sessionmaker[Session]) -> Iterator[TestClient]:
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


@pytest.mark.parametrize("profile", ["PR", "ST"])
@pytest.mark.parametrize("user_id", ["user-p2-recepcao", "user-inativo"])
def test_DetalheInexistenteEForaDoEscopoRespondemIgual(
    client: TestClient, user_id: str, profile: str
) -> None:
    # SPEC-015, cenario 3.4: a resposta inteira e a mesma, e nao so o codigo.
    outside = _get(client, profile, f"{PATH}/{user_id}")
    missing = _get(client, profile, f"{PATH}/nao-existe")

    _assert_forbidden(outside)
    assert (missing.status_code, missing.json()) == (outside.status_code, outside.json())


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


# Filtro "Convite pendente", busca e paginas (SPEC-015, cenario 1.6 e SC-004) ----------

P1_GUESTS = ["conv-p1-cozinha", "conv-p1-recepcao"]
P1_ACTIVE = ["user-p1-cozinha", "user-p1-recepcao"]


@pytest.fixture
def guests(factory: sessionmaker[Session]) -> None:
    """Um convidado e um convite expirado na `property-1` e um convidado na `property-2`,
    com um perfil em todos e o mesmo nome em uma pessoa de cada propriedade."""

    invited = [
        ("conv-p1-recepcao", "invited", ("property-1", "sector-reception", "jt-recepcionista")),
        ("conv-p1-cozinha", "invitation_expired", ("property-1", "sector-kitchen", "jt-cozinheiro")),
        ("conv-p2-recepcao", "invited", ("property-2", "sector-reception", "jt-recepcionista")),
    ]
    with factory.begin() as session:
        session.add(RoleModel(code="recepcao", name="Recepção", protected=False))
        for user_id in ("user-p1-cozinha", "user-p2-recepcao"):
            user = session.get(UserModel, user_id)
            user.first_name, user.last_name = "Carla", "Dias"
        for user_id, status, _ in invited:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    invitation_sent_at=datetime(2026, 12, 1, 10, 0, tzinfo=UTC),
                    invitation_expires_at=datetime(2100, 1, 1, 12, 0, tzinfo=UTC),
                )
            )
        session.flush()
        for user_id, _, (property_id, sector_id, job_title_id) in invited:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )
        for user_id in [*ALL_ACTIVE, *(guest[0] for guest in invited)]:
            session.add(UserRoleModel(user_id=user_id, role_code="recepcao"))


@pytest.mark.parametrize(
    "profile, expected",
    [
        ("SE", [*P1_GUESTS, "conv-p2-recepcao"]),
        ("PR", P1_GUESTS),
        ("ST", ["conv-p1-recepcao"]),
    ],
)
def test_ConvitePendenteSoNoAlcanceComTotalCoerente(
    client: TestClient, guests: None, profile: str, expected: list[str]
) -> None:
    response = _get(client, profile, status="pendingInvitation")
    first = _get(client, profile, status="pendingInvitation", pageSize="1")

    assert _ids(response) == expected
    assert _total(response) == _total(first) == len(expected)


@pytest.mark.parametrize(
    "params, expected",
    [
        ({"search": "carla"}, ["user-p1-cozinha"]),
        ({"search": "exemplo.com"}, [*P1_GUESTS, *P1_ACTIVE]),
        ({"status": "active"}, P1_ACTIVE),
        ({"status": "pendingInvitation", "search": "conv-p"}, P1_GUESTS),
        ({"role": "recepcao"}, [*P1_GUESTS, *P1_ACTIVE]),
        ({"propertyId": "property-1"}, [*P1_GUESTS, *P1_ACTIVE]),
        ({"propertyId": "property-2"}, []),
        ({"sectorId": "sector-reception"}, ["conv-p1-recepcao", "user-p1-recepcao"]),
        ({"jobTitleId": "jt-recepcionista"}, ["conv-p1-recepcao", "user-p1-recepcao"]),
        ({"createdFrom": "2000-01-01", "createdTo": "2100-01-01"}, [*P1_GUESTS, *P1_ACTIVE]),
    ],
    ids=[
        "nome",
        "email",
        "situacao",
        "pendente-e-email",
        "perfil",
        "propriedade",
        "outra-propriedade",
        "setor",
        "cargo",
        "periodo",
    ],
)
def test_BuscaECadaFiltroNaoDevolvemNemContamForaDoAlcance(
    client: TestClient, guests: None, params: dict[str, str], expected: list[str]
) -> None:
    # Com `users.personalData.read`, para a busca tambem comparar o e-mail (ADR-055, item 5).
    app.dependency_overrides[get_permission_resolver] = lambda: ScopeResolver(
        USERS_READ, (GrantedPermission(PERSONAL_DATA_READ),)
    )

    response = _get(client, "PR", **params)

    assert _ids(response) == expected
    assert _total(response) == len(expected)


def test_PaginaSeguinteUsaOEscopoVigenteNoMomentoDela(
    client: TestClient, factory: sessionmaker[Session], guests: None
) -> None:
    first = _get(client, "PR", pageSize="1")
    with factory.begin() as session:
        session.get(UserOfficialLinkModel, REQUESTER_ID).property_id = "property-2"
    second = _get(client, "PR", pageSize="1", page="2")

    assert _total(first) == 4
    # A property-2 tem a Carla, o convidado e, agora, quem consulta.
    assert _total(second) == 3
    assert len(_ids(second)) == 1
    assert set(_ids(second)) <= {"conv-p2-recepcao", "user-p1-recepcao", "user-p2-recepcao"}
