"""Apoio dos testes de contrato do catalogo de cargos (TASK-ORG-004)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from typing import Any

from fastapi.testclient import TestClient
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from users_api_official_link_stub import OfficialLinkStub

from org_api.api.dependencies import (
    get_audit_trail,
    get_job_title_code_sequence,
    get_job_title_repository,
    get_job_title_service,
    get_official_link_reader,
    get_permission_resolver,
)
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.job_title_service import JobTitleService
from org_api.application.ports.job_title_usage_inspector import JobTitleUsage
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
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

BACKDATED_AT = datetime(2020, 1, 2, 3, 4, 5, tzinfo=UTC)

ADMIN_TOKEN = "token-admin"
READER_TOKEN = "token-leitura"
EDITOR_TOKEN = "token-edicao"
CREATOR_TOKEN = "token-so-cadastro"
SCOPED_TOKEN = "token-escopo-setor"
INVALID_TOKEN = "token-invalido"
UNAVAILABLE_TOKEN = "token-indisponivel"
PASSWORD_CHANGE_TOKEN = "token-senha-temporaria"

ALL_PERMISSIONS = (JOB_TITLES_READ, JOB_TITLES_CREATE, JOB_TITLES_UPDATE, JOB_TITLES_DELETE)


@dataclass
class JobTitleContractResolver:
    """Substitui a Auth API: cada token representa um cenario de autorizacao."""

    calls: list[tuple[str, str | None]] = field(default_factory=list)

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        self.calls.append((access_token, correlation_id))

        if access_token == INVALID_TOKEN:
            raise AccessTokenRejectedError
        if access_token == UNAVAILABLE_TOKEN:
            raise PermissionResolutionUnavailableError
        if access_token == PASSWORD_CHANGE_TOKEN:
            raise PasswordChangeRequiredError
        if access_token == ADMIN_TOKEN:
            return _principal("admin-1", *ALL_PERMISSIONS)
        if access_token == READER_TOKEN:
            return _principal("reader-1", JOB_TITLES_READ)
        if access_token == EDITOR_TOKEN:
            return _principal("editor-1", JOB_TITLES_READ, JOB_TITLES_UPDATE)
        if access_token == CREATOR_TOKEN:
            return _principal("creator-1", JOB_TITLES_CREATE)
        if access_token == SCOPED_TOKEN:
            return Principal(
                user_id="scoped-1",
                permissions=(
                    GrantedPermission(JOB_TITLES_READ),
                    GrantedPermission(JOB_TITLES_CREATE, scope="sector"),
                ),
            )

        raise AccessTokenRejectedError


@dataclass
class JobTitleContractUsage:
    """Uso do cargo definido pelo teste; por padrao, o cargo nao esta em uso."""

    usage: JobTitleUsage = field(default_factory=JobTitleUsage)

    def inspect(self, job_title_id: str) -> JobTitleUsage:
        del job_title_id
        return self.usage


@dataclass
class JobTitleContractContext:
    client: TestClient
    resolver: JobTitleContractResolver
    repository: InMemoryJobTitleRepository
    audit: InMemoryAuditTrail
    usage: JobTitleContractUsage

    def headers(self, token: str = ADMIN_TOKEN) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def create(self, name: str = "Recepcionista", **extra: Any) -> dict[str, Any]:
        response = self.client.post(
            "/api/v1/job-titles",
            json={"name": name, **extra},
            headers=self.headers(),
        )
        assert response.status_code == 201, response.text
        return response.json()["data"]

    def backdate(self, job_title_id: str) -> str:
        """Leva a ultima alteracao do cargo para um instante antigo e devolve o `updatedAt`
        dele, para comparar com o da alteracao seguinte (SPEC-007, D2)."""

        job_title = self.repository.get_by_id(job_title_id)
        assert job_title is not None
        self.repository.save(replace(job_title, updated_at=BACKDATED_AT), NO_HISTORY)
        return BACKDATED_AT.isoformat().replace("+00:00", "Z")


def _principal(user_id: str, *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


def job_title_contract_context() -> Iterator[JobTitleContractContext]:
    resolver = JobTitleContractResolver()
    audit = InMemoryAuditTrail()
    repository = InMemoryJobTitleRepository()
    sequence = InMemoryCodeSequence()
    usage = JobTitleContractUsage()

    def service() -> JobTitleService:
        return JobTitleService(
            repository=repository,
            code_sequence=sequence,
            audit_trail=audit,
            cancellations=build_cancellations(audit),
            history_recorder=history_recorder(),
            usage_inspector=usage,
        )

    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    # Vinculo de quem chama, para o escopo `property` (SPEC-020): stub sem rede.
    app.dependency_overrides[get_official_link_reader] = lambda: OfficialLinkStub()
    app.dependency_overrides[get_job_title_repository] = lambda: repository
    app.dependency_overrides[get_job_title_code_sequence] = lambda: sequence
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_job_title_service] = service

    try:
        yield JobTitleContractContext(
            client=TestClient(app),
            resolver=resolver,
            repository=repository,
            audit=audit,
            usage=usage,
        )
    finally:
        app.dependency_overrides.clear()
