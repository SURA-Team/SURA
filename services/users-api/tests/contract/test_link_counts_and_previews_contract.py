"""Contagens por cargo e previas de colaboradores (SPEC-011, T006).

`countJobTitleUserLinks`, `listJobTitleUserPreviews` e `listPropertyUserPreviews`, com a
Auth API simulada.
"""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from openapi_support import assert_matches
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_official_link_repository,
    get_permission_resolver,
    get_user_link_repository,
)
from users_api.api.internal_auth import INTERNAL_OPERATION_CONSUMERS
from users_api.domain.permissions import (
    LINKS_READ,
    USERS_READ,
    GrantedPermission,
    Principal,
)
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

COUNTS = "/api/v1/users/job-title-link-counts"
JOB_PREVIEWS = "/api/v1/users/job-title-user-previews"
PROPERTY_PREVIEWS = "/api/v1/users/property-user-previews"
# (id, nome, situacao, propriedade, setor, cargo)
USERS = [
    ("u-1", "Ana", "active", "property-1", "sector-a", "job-reception"),
    ("u-2", "Bruno", "blocked", "property-1", "sector-b", "job-reception"),
    ("u-3", None, "registration_pending", "property-1", "sector-a", "job-reception"),
    ("u-4", "Carla", "active", "property-2", "sector-a", "job-reception"),
    ("u-5", "Aaron", "invited", "property-1", "sector-a", "job-reception"),
    ("u-6", "Davi", "inactive", "property-2", "sector-a", "job-reception"),
    ("u-7", "Elisa", "active", "property-2", "sector-a", "job-cook"),
    ("u-8", "Fabio", "active", "property-1", "sector-a", "job-cook"),
]
PERMISSIONS = {
    "geral": (GrantedPermission(LINKS_READ), GrantedPermission(USERS_READ)),
    "propriedade": (
        GrantedPermission(LINKS_READ, "property"),
        GrantedPermission(USERS_READ, "property"),
    ),
    "setor": (GrantedPermission(USERS_READ, "sector"),),
    "nada": (),
}


class FakeResolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return Principal(user_id="u-1", permissions=PERMISSIONS[access_token])


@pytest.fixture
def api() -> Iterator[SimpleNamespace]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)

    with factory.begin() as session:
        for user_id, name, status, *_ in USERS:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    first_name=name,
                )
            )
        session.flush()
        for user_id, _, _, property_id, sector_id, job_title_id in USERS:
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
    app.dependency_overrides[get_permission_resolver] = lambda: FakeResolver()
    client = TestClient(app)

    def get(path: str, token: str, **params: object):
        return client.get(path, params=params, headers={"Authorization": f"Bearer {token}"})

    try:
        yield SimpleNamespace(get=get)
    finally:
        app.dependency_overrides.clear()


def _data(response, schema: str | None = None):
    assert response.status_code == 200, response.text
    data = response.json()["data"]
    for item in data["items"] if schema != "JobTitleUserPreviews" else [data]:
        assert_matches(item, schema)
    return data


def test_counts_skip_guests_and_inactive_and_keep_order(api):
    data = _data(
        api.get(COUNTS, "geral", jobTitleId=["job-reception", "job-none", "job-cook"]),
        "JobTitleUserLinkCount",
    )

    assert [
        (item["jobTitleId"], item["linkedUsersCount"], item["propertiesCount"])
        for item in data["items"]
    ] == [("job-reception", 4, 2), ("job-none", 0, 0), ("job-cook", 2, 2)]


def test_counts_restricted_to_sector(api):
    data = _data(
        api.get(COUNTS, "geral", jobTitleId="job-reception", sectorId="sector-a"),
        "JobTitleUserLinkCount",
    )

    assert data["items"][0]["linkedUsersCount"] == 3


@pytest.mark.parametrize("token", ["propriedade", "nada"])
def test_counts_refuse_scoped_or_missing_permission(api, token):
    response = api.get(COUNTS, token, jobTitleId="job-reception")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


@pytest.mark.parametrize(
    ("path", "params"),
    [
        (COUNTS, {}),
        (COUNTS, {"jobTitleId": [f"job-{index}" for index in range(101)]}),
        (COUNTS, {"jobTitleId": "a", "sectorId": ["a", "b"]}),
        (JOB_PREVIEWS, {"jobTitleId": "a", "limit": 6}),
        (PROPERTY_PREVIEWS, {"propertyId": "a", "limit": 0}),
        (PROPERTY_PREVIEWS, {"propertyId": "a", "outro": "x"}),
    ],
)
def test_invalid_parameters(api, path, params):
    assert api.get(path, "geral", **params).status_code == 400


def test_job_title_previews_with_total_and_without_guests(api):
    data = _data(
        api.get(JOB_PREVIEWS, "geral", jobTitleId="job-reception"),
        "JobTitleUserPreviews",
    )

    assert [item["name"] for item in data["items"]] == ["Ana", "Bruno", "Carla"]
    assert data["totalCount"] == 4


@pytest.mark.parametrize(
    ("token", "names"), [("propriedade", ["Ana", "Bruno"]), ("setor", ["Ana"])]
)
def test_job_title_previews_scoped_omit_total(api, token, names):
    data = _data(
        api.get(JOB_PREVIEWS, token, jobTitleId="job-reception"),
        "JobTitleUserPreviews",
    )

    assert [item["name"] for item in data["items"]] == names
    assert "totalCount" not in data


def test_property_previews_limit_per_property(api):
    data = _data(
        api.get(
            PROPERTY_PREVIEWS, "geral", propertyId=["property-2", "property-1", "x"], limit=2
        ),
        "PropertyUserPreviews",
    )

    assert [
        (item["propertyId"], [user["name"] for user in item["users"]])
        for item in data["items"]
    ] == [("property-2", ["Carla", "Elisa"]), ("property-1", ["Ana", "Bruno"]), ("x", [])]


def test_property_previews_omit_properties_out_of_reach(api):
    data = _data(
        api.get(PROPERTY_PREVIEWS, "propriedade", propertyId=["property-1", "property-2"]),
        "PropertyUserPreviews",
    )

    assert [item["propertyId"] for item in data["items"]] == ["property-1"]


@pytest.mark.parametrize(
    ("path", "params"),
    [(JOB_PREVIEWS, {"jobTitleId": "a"}), (PROPERTY_PREVIEWS, {"propertyId": "a"})],
)
def test_previews_require_users_read(api, path, params):
    assert api.get(path, "nada", **params).status_code == 403


def test_only_structure_consumes_the_new_operations():
    for operation_id in (
        "countJobTitleUserLinks",
        "listJobTitleUserPreviews",
        "listPropertyUserPreviews",
    ):
        assert INTERNAL_OPERATION_CONSUMERS[operation_id] == {"estrutura-organizacional"}
