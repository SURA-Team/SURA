"""countStructureUserLinks do contrato de Usuarios (SPEC-010, FR-011, D4 e D14)."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_official_link_repository,
    get_permission_resolver,
    get_user_link_repository,
)
from users_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from users_api.domain.permissions import LINKS_READ, GrantedPermission, Principal
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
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

PATH = "/api/v1/users/structure-link-counts"
SECTOR_PATH = "/api/v1/users/sector-link-counts"
AUTHORIZED = {"Authorization": "Bearer com-permissao"}
# (id, situacao, propriedade, setor, cargo)
USERS = [
    ("u-ativo", "active", "property-1", "reception", "receptionist"),
    ("u-pendente", "registration_pending", "property-2", "reception", "receptionist"),
    ("u-bloqueado", "blocked", "property-1", "reception", "manager"),
    ("u-convidado", "invited", "property-1", "reception", "receptionist"),
    ("u-expirado", "invitation_expired", "property-2", "reception", "concierge"),
    ("u-cancelado", "invitation_cancelled", "property-1", "reception", "receptionist"),
    ("u-inativo", "inactive", "property-1", "reception", "receptionist"),
    ("u-outro-setor", "active", "property-1", "kitchen", "manager"),
]


class FakeResolver:
    """Permissoes por token, no lugar da Auth API."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del correlation_id
        errors = {
            "recusado": AccessTokenRejectedError,
            "senha-temporaria": PasswordChangeRequiredError,
            "auth-fora": PermissionResolutionUnavailableError,
        }
        if access_token in errors:
            raise errors[access_token]
        granted = {
            "com-permissao": (GrantedPermission(LINKS_READ),),
            "escopo-propriedade": (GrantedPermission(LINKS_READ, "property"),),
            "escopo-setor": (GrantedPermission(LINKS_READ, "sector"),),
        }

        # O usuario do token tem vinculo: o escopo nao vira 403 por falta de vinculo.
        return Principal(permissions=granted.get(access_token, ()), user_id="u-ativo")


@pytest.fixture
def client() -> Iterator[TestClient]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        for user_id, status, *_ in USERS:
            session.add(UserModel(id=user_id, email=f"{user_id}@exemplo.com", status=status))
        session.flush()
        for user_id, _, property_id, sector_id, job_title_id in USERS:
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )

    app.dependency_overrides[get_user_link_repository] = lambda: PostgresUserLinkRepository(
        factory
    )
    app.dependency_overrides[get_official_link_repository] = lambda: PostgresOfficialLinkRepository(
        factory
    )
    app.dependency_overrides[get_permission_resolver] = FakeResolver
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _item(sector_id: str | None, job_title_id: str | None, linked: int, pending: int) -> dict:
    return {
        "sectorId": sector_id,
        "jobTitleId": job_title_id,
        "linkedUsersCount": linked,
        "pendingInvitationsCount": pending,
    }


def _items(client: TestClient, params: dict[str, Any], path: str = PATH) -> list[dict]:
    response = client.get(path, params=params, headers=AUTHORIZED)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"success", "data"}
    assert set(body["data"]) == {"items"}
    return body["data"]["items"]


def test_PorSetorUmItemEmTodasAsPropriedadesECargos(client: TestClient) -> None:
    assert _items(client, {"sectorId": "reception"}) == [_item("reception", None, 3, 2)]


def test_PorCargoUmItemPorCargoEmTodosOsSetores(client: TestClient) -> None:
    params = {"jobTitleId": ["manager", "receptionist", "manager", "desconhecido"]}

    assert _items(client, params) == [
        _item(None, "manager", 2, 0),
        _item(None, "receptionist", 2, 1),
        _item(None, "desconhecido", 0, 0),
    ]


def test_PorSetorECargoContaSoNoSetorInformado(client: TestClient) -> None:
    params = {"sectorId": "reception", "jobTitleId": ["manager", "concierge"]}

    assert _items(client, params) == [
        _item("reception", "manager", 1, 0),
        _item("reception", "concierge", 0, 1),
    ]


def test_SetorDesconhecidoContaZero(client: TestClient) -> None:
    assert _items(client, {"sectorId": "desconhecido"}) == [_item("desconhecido", None, 0, 0)]


def test_OCriterioEOMesmoDeCountSectorUserLinks(client: TestClient) -> None:
    pairs = _items(
        client, {"sectorId": "reception", "propertyId": ["property-1", "property-2"]}, SECTOR_PATH
    )
    [total] = _items(client, {"sectorId": "reception"})

    for count in ("linkedUsersCount", "pendingInvitationsCount"):
        assert total[count] == sum(pair[count] for pair in pairs)


@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({}, "sectorId"),
        ({"sectorId": ""}, "sectorId"),
        ({"sectorId": ["reception", "kitchen"]}, "sectorId"),
        ({"jobTitleId": ["manager", ""]}, "jobTitleId"),
        ({"jobTitleId": [f"cargo-{index}" for index in range(101)]}, "jobTitleId"),
        ({"sectorId": "reception", "propertyId": "property-1"}, "propertyId"),
    ],
)
def test_ParametroInvalidoRetorna400(client: TestClient, params: dict, field: str) -> None:
    response = client.get(PATH, params=params, headers=AUTHORIZED)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"] == {"field": field}


def test_AceitaAte100Cargos(client: TestClient) -> None:
    ids = [f"cargo-{index}" for index in range(100)]

    assert [item["jobTitleId"] for item in _items(client, {"jobTitleId": ids})] == ids


@pytest.mark.parametrize("token", ["sem-permissao", "escopo-propriedade", "escopo-setor"])
def test_PermissaoAusenteOuSoComEscopoRetorna403(client: TestClient, token: str) -> None:
    response = client.get(
        PATH, params={"sectorId": "reception"}, headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"
    assert response.json()["error"]["details"] == {"requiredPermission": "users.links.read"}


@pytest.mark.parametrize(
    ("token", "status_code", "code"),
    [
        ("recusado", 401, "AUTH_ACCESS_TOKEN_FAILED"),
        ("senha-temporaria", 403, "AUTH_PASSWORD_CHANGE_REQUIRED"),
        ("auth-fora", 503, "SERVICE_UNAVAILABLE"),
    ],
)
def test_RespostaDaAuthApiDefineOErro(
    client: TestClient, token: str, status_code: int, code: str
) -> None:
    response = client.get(
        PATH, params={"sectorId": "reception"}, headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == status_code
    assert response.json()["error"]["code"] == code
