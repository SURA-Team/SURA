"""API de cargos com o duble de Usuarios ligado, para os numeros da SPEC-011."""

from __future__ import annotations

from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

from fastapi.testclient import TestClient
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from users_api_aggregates_stub import UsersAggregatesStub
from users_api_official_link_stub import OfficialLinkStub

from org_api.api.dependencies import (
    get_job_title_service,
    get_official_link_reader,
    get_permission_resolver,
)
from org_api.application.job_title_service import JobTitleService
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryJobTitleRepository,
)
from org_api.main import app

HEADERS = {"Authorization": "Bearer token"}
PROPERTY_NAMES = {"property-1": "Hotel Curitiba Centro"}


class _Resolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        codes = (JOB_TITLES_READ, JOB_TITLES_CREATE, JOB_TITLES_UPDATE)

        return Principal(user_id="admin", permissions=tuple(GrantedPermission(c) for c in codes))


class _Properties:
    def get_by_ids(self, property_ids: tuple[str, ...]) -> dict[str, Any]:
        return {
            key: SimpleNamespace(data=SimpleNamespace(name=PROPERTY_NAMES[key]))
            for key in property_ids
            if key in PROPERTY_NAMES
        }


def job_title_counts_context() -> Iterator[SimpleNamespace]:
    users = UsersAggregatesStub()
    repository = InMemoryJobTitleRepository()
    sequence = InMemoryCodeSequence()

    def service() -> JobTitleService:
        audit = InMemoryAuditTrail()
        return JobTitleService(
            repository=repository,
            code_sequence=sequence,
            audit_trail=audit,
            cancellations=build_cancellations(audit),
            history_recorder=history_recorder(),
            aggregates=users.aggregates(),
            properties=_Properties(),
        )

    app.dependency_overrides[get_permission_resolver] = _Resolver
    app.dependency_overrides[get_official_link_reader] = OfficialLinkStub
    app.dependency_overrides[get_job_title_service] = service
    client = TestClient(app)

    def create(name: str) -> str:
        response = client.post("/api/v1/job-titles", json={"name": name}, headers=HEADERS)
        assert response.status_code == 201, response.text
        return response.json()["data"]["id"]

    def inactivate(job_title_id: str) -> None:
        path = f"/api/v1/job-titles/{job_title_id}/inactivate"
        assert client.post(path, headers=HEADERS).status_code == 200

    def listing(**params: object) -> dict[str, Any]:
        response = client.get("/api/v1/job-titles", params=params, headers=HEADERS)
        assert response.status_code == 200, response.text
        return response.json()

    def detail(job_title_id: str) -> dict[str, Any]:
        response = client.get(f"/api/v1/job-titles/{job_title_id}", headers=HEADERS)
        assert response.status_code == 200, response.text
        return response.json()

    try:
        yield SimpleNamespace(
            users=users,
            create=create,
            inactivate=inactivate,
            listing=listing,
            detail=detail,
        )
    finally:
        app.dependency_overrides.clear()
