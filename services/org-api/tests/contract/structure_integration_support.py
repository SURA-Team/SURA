"""Apoio dos testes de contrato da integracao entre setores, tipos de propriedade e cargos
(TASK-ORG-015).

Ao contrario dos outros apoios, este nao substitui os servicos nem os catalogos: so troca
a Auth API, a auditoria e os repositorios por versoes em memoria compartilhadas, e simula
o Servico de Usuarios no transporte HTTP do cliente real. Assim o vinculo por tipo, a
presenca do setor e os bloqueios usam a ligacao real do `org-api`.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, ClassVar

from fastapi.testclient import TestClient
from history_support import history_recorder
from users_api_official_link_stub import OfficialLinkStub
from users_api_sector_stub import UsersApiSectorStub

from org_api.api.dependencies import (
    get_audit_trail,
    get_history_recorder,
    get_invitation_cancellation_client,
    get_job_title_code_sequence,
    get_job_title_repository,
    get_official_link_reader,
    get_permission_resolver,
    get_property_repository,
    get_property_type_sector_repository,
    get_sector_code_sequence,
    get_sector_job_title_repository,
    get_sector_repository,
    get_users_api_client,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    PROPERTIES_READ,
    PROPERTIES_UPDATE,
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTOR_JOB_TITLES_UPDATE,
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
    InMemorySectorJobTitleRepository,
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
            PROPERTIES_READ,
            PROPERTIES_UPDATE,
            PROPERTY_TYPES_SECTORS_UPDATE,
            JOB_TITLES_READ,
            JOB_TITLES_CREATE,
            JOB_TITLES_UPDATE,
            JOB_TITLES_DELETE,
            SECTOR_JOB_TITLES_UPDATE,
        )
    ),
)


class _Resolver:
    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del access_token, correlation_id
        return ADMIN


@dataclass
class SectorJobTitleCascade:
    """Inativacao em cascata da `RN-ORG-94`, descontinuada, sobre o repositorio de cargos.

    Guarda os cargos que cada setor recebeu por `replaceSectorJobTitles` (o cadastro de
    setor nao recebe cargos desde a TASK-ORG-021). `inactivate_by_sector` inativa de
    verdade os cargos do setor: se a cascata voltar a ser chamada, os cargos mudam, e o
    teste que confere que eles continuam ativos falha.
    """

    job_titles: InMemoryJobTitleRepository
    by_sector: dict[str, tuple[str, ...]] = field(default_factory=dict)

    def inactivate_by_sector(self, sector_id: str) -> tuple[str, ...]:
        inactivated = []
        for job_title_id in self.by_sector.get(sector_id, ()):
            job_title = self.job_titles.get_by_id(job_title_id)
            if job_title is not None and job_title.is_active:
                self.job_titles.save(job_title.inactivate(), NO_HISTORY)
                inactivated.append(job_title_id)

        return tuple(inactivated)


@dataclass
class IntegrationContext:
    client: TestClient
    sectors: InMemorySectorRepository
    property_type_sectors: InMemoryPropertyTypeSectorRepository
    properties: InMemoryPropertyRepository
    audit: InMemoryAuditTrail
    cascade: SectorJobTitleCascade
    users: UsersApiSectorStub
    job_titles: InMemoryJobTitleRepository
    sector_job_titles: InMemorySectorJobTitleRepository

    headers: ClassVar[dict[str, str]] = {"Authorization": "Bearer token-admin"}

    def create_sector(self, name: str = "Recepção", **extra: Any) -> dict[str, Any]:
        response = self.client.post(
            "/api/v1/sectors",
            json={"name": name, "type": "operational", **extra},
            headers=self.headers,
        )
        assert response.status_code == 201, response.text
        return response.json()["data"]

    def get_sector(self, sector_id: str):
        return self.client.get(f"/api/v1/sectors/{sector_id}", headers=self.headers)

    def inactivate_sector(self, sector_id: str):
        etag = self.get_sector(sector_id).headers["ETag"]
        return self.client.post(
            f"/api/v1/sectors/{sector_id}/inactivate",
            headers={**self.headers, "If-Match": etag},
        )

    def create_job_title(self, name: str) -> dict[str, Any]:
        response = self.client.post("/api/v1/job-titles", json={"name": name}, headers=self.headers)
        assert response.status_code == 201, response.text
        return response.json()["data"]

    def inactivate_job_title(self, job_title_id: str):
        return self.client.post(
            f"/api/v1/job-titles/{job_title_id}/inactivate", headers=self.headers
        )

    def get_sector_job_titles(self, sector_id: str):
        return self.client.get(f"/api/v1/sectors/{sector_id}/job-titles", headers=self.headers)

    def replace_sector_job_titles(
        self, sector_id: str, job_title_ids: list[str], if_match: str | None = "atual"
    ):
        """Substitui a lista; `if_match="atual"` usa o `ETag` lido na hora."""

        headers = dict(self.headers)
        if if_match == "atual":
            before = len(self.users.requests)
            if_match = self.get_sector_job_titles(sector_id).headers["ETag"]
            # A leitura do `ETag` consulta os numeros da SPEC-011; `requests` fica so
            # com o que a escrita pede.
            del self.users.requests[before:]
        if if_match is not None:
            headers["If-Match"] = if_match
        response = self.client.put(
            f"/api/v1/sectors/{sector_id}/job-titles",
            json={"jobTitleIds": job_title_ids},
            headers=headers,
        )
        if response.status_code == 200:
            self.cascade.by_sector[sector_id] = tuple(job_title_ids)
        return response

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
    sector_job_titles = InMemorySectorJobTitleRepository(sectors, job_titles)
    audit = InMemoryAuditTrail()
    cascade = SectorJobTitleCascade(job_titles)
    users = UsersApiSectorStub()
    users_client = users.client()
    cancellation_client = users.cancellation_client()

    app.dependency_overrides[get_permission_resolver] = _Resolver
    # Vinculo de quem chama, para o escopo `property` (SPEC-020): stub sem rede.
    app.dependency_overrides[get_official_link_reader] = lambda: OfficialLinkStub()
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_sector_repository] = lambda: sectors
    # Uma sequencia por teste, para que o primeiro setor de cada um seja SET-0001.
    sector_codes = InMemoryCodeSequence()
    app.dependency_overrides[get_sector_code_sequence] = lambda: sector_codes
    app.dependency_overrides[get_property_type_sector_repository] = lambda: property_type_sectors
    app.dependency_overrides[get_property_repository] = lambda: properties
    app.dependency_overrides[get_job_title_repository] = lambda: job_titles
    app.dependency_overrides[get_job_title_code_sequence] = lambda: job_title_codes
    app.dependency_overrides[get_sector_job_title_repository] = lambda: sector_job_titles
    recorder = history_recorder()
    app.dependency_overrides[get_history_recorder] = lambda: recorder
    app.dependency_overrides[get_users_api_client] = lambda: users_client
    app.dependency_overrides[get_invitation_cancellation_client] = lambda: cancellation_client

    try:
        yield IntegrationContext(
            client=TestClient(app),
            sectors=sectors,
            property_type_sectors=property_type_sectors,
            properties=properties,
            audit=audit,
            cascade=cascade,
            users=users,
            job_titles=job_titles,
            sector_job_titles=sector_job_titles,
        )
    finally:
        app.dependency_overrides.clear()
