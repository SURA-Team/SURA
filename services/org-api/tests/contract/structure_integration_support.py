"""Apoio dos testes de contrato da integracao entre setores, tipos de propriedade e cargos
(TASK-ORG-015).

Ao contrario dos outros apoios, este nao substitui os servicos nem os catalogos: so troca
a Auth API, a auditoria e os repositorios por versoes em memoria compartilhadas. Assim o
vinculo por tipo, a presenca do setor e os bloqueios usam a ligacao real do `org-api`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, ClassVar

from fastapi.testclient import TestClient

from org_api.api.dependencies import (
    get_audit_trail,
    get_job_title_catalog,
    get_job_title_code_sequence,
    get_job_title_repository,
    get_permission_resolver,
    get_property_repository,
    get_property_type_sector_repository,
    get_sector_repository,
)
from org_api.domain.job_title import JobTitleRef
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_CREATE,
    SECTORS_READ,
    SECTORS_UPDATE,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryCodeSequence,
    InMemoryJobTitleRepository,
    InMemoryPropertyRepository,
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorRepository,
)
from org_api.main import app

ADMIN = Principal(
    user_id="admin-1",
    permissions=tuple(
        GrantedPermission(code)
        for code in (
            SECTORS_READ,
            SECTORS_CREATE,
            SECTORS_UPDATE,
            PROPERTY_TYPES_SECTORS_UPDATE,
            JOB_TITLES_READ,
            JOB_TITLES_CREATE,
            JOB_TITLES_UPDATE,
            JOB_TITLES_DELETE,
        )
    ),
)


class _Resolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del access_token, correlation_id
        return ADMIN


@dataclass
class SectorJobTitleCatalog:
    """Catalogo de cargos sobre o repositorio de cargos, que guarda os cargos de cada setor.

    A lista de cargos do setor e da TASK-ORG-010 e ainda nao existe no `org-api`. Ate la,
    este catalogo resolve os cargos ativos do cadastro de setor e guarda a relacao com o
    setor criado. `inactivate_by_sector` e a operacao da `RN-ORG-94`, descontinuada:
    inativa de verdade os cargos do setor. Se a inativacao em cascata voltar a ser
    chamada, os cargos mudam, e o teste que confere que eles continuam ativos falha.
    """

    job_titles: InMemoryJobTitleRepository
    by_sector: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def find_by_ids(self, job_title_ids: tuple[str, ...]) -> dict[str, JobTitleRef]:
        found = {}
        for job_title_id in job_title_ids:
            job_title = self.job_titles.get_by_id(job_title_id)
            if job_title is not None and job_title.is_active:
                found[job_title_id] = JobTitleRef(job_title_id, job_title.name)

        return found

    def inactivate_by_sector(self, sector_id: str) -> tuple[str, ...]:
        inactivated = []
        for job_title_id in self.by_sector.get(sector_id, ()):
            job_title = self.job_titles.get_by_id(job_title_id)
            if job_title is not None and job_title.is_active:
                self.job_titles.save(job_title.inactivate())
                inactivated.append(job_title_id)

        return tuple(inactivated)


@dataclass
class IntegrationContext:
    client: TestClient
    sectors: InMemorySectorRepository
    property_type_sectors: InMemoryPropertyTypeSectorRepository
    properties: InMemoryPropertyRepository
    job_title_catalog: SectorJobTitleCatalog

    headers: ClassVar[dict[str, str]] = {"Authorization": "Bearer token-admin"}

    def create_sector(self, name: str = "Recepção", **extra: Any) -> dict[str, Any]:
        response = self.client.post(
            "/api/v1/sectors",
            json={"name": name, "type": "operational", "jobTitleIds": [], **extra},
            headers=self.headers,
        )
        assert response.status_code == 201, response.text
        created = response.json()["data"]
        self.job_title_catalog.by_sector[created["id"]] = tuple(extra.get("jobTitleIds", ()))
        return created

    def get_sector(self, sector_id: str):
        return self.client.get(f"/api/v1/sectors/{sector_id}", headers=self.headers)

    def inactivate_sector(self, sector_id: str):
        etag = self.get_sector(sector_id).headers["ETag"]
        return self.client.post(
            f"/api/v1/sectors/{sector_id}/inactivate",
            headers={**self.headers, "If-Match": etag},
        )

    def replace_type_sectors(self, property_type: str, sector_ids: list[str]):
        etag = self.client.get(
            f"/api/v1/property-types/{property_type}/sectors", headers=self.headers
        ).headers["ETag"]
        return self.client.put(
            f"/api/v1/property-types/{property_type}/sectors",
            json={"sectorIds": sector_ids},
            headers={**self.headers, "If-Match": etag},
        )


def integration_context() -> Iterator[IntegrationContext]:
    sectors = InMemorySectorRepository()
    property_type_sectors = InMemoryPropertyTypeSectorRepository(sectors)
    properties = InMemoryPropertyRepository()
    job_titles = InMemoryJobTitleRepository()
    job_title_codes = InMemoryCodeSequence()
    audit = InMemoryAuditTrail()
    job_title_catalog = SectorJobTitleCatalog(job_titles)

    app.dependency_overrides[get_permission_resolver] = _Resolver
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_sector_repository] = lambda: sectors
    app.dependency_overrides[get_property_type_sector_repository] = lambda: property_type_sectors
    app.dependency_overrides[get_property_repository] = lambda: properties
    app.dependency_overrides[get_job_title_repository] = lambda: job_titles
    app.dependency_overrides[get_job_title_code_sequence] = lambda: job_title_codes
    app.dependency_overrides[get_job_title_catalog] = lambda: job_title_catalog

    try:
        yield IntegrationContext(
            client=TestClient(app),
            sectors=sectors,
            property_type_sectors=property_type_sectors,
            properties=properties,
            job_title_catalog=job_title_catalog,
        )
    finally:
        app.dependency_overrides.clear()
