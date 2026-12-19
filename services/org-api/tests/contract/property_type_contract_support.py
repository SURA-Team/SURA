"""Apoio dos testes de contrato dos setores por tipo de propriedade (TASK-ORG-002)."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field

from fastapi.testclient import TestClient
from history_support import history_recorder
from invitation_cancellation_support import build_cancellations
from users_api_official_link_stub import OfficialLinkStub

from org_api.api.dependencies import (
    get_audit_trail,
    get_official_link_reader,
    get_permission_resolver,
    get_property_type_sector_service,
)
from org_api.application.ports.permission_resolver import (
    AccessTokenRejectedError,
    PasswordChangeRequiredError,
    PermissionResolutionUnavailableError,
)
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    SectorRemovalLinks,
)
from org_api.application.ports.sector_catalog import SectorRef
from org_api.application.property_type_sector_service import PropertyTypeSectorService
from org_api.domain.permissions import (
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_READ,
    GrantedPermission,
    Principal,
)
from org_api.infrastructure.audit import InMemoryAuditTrail
from org_api.infrastructure.repositories import (
    InMemoryPropertyTypeSectorRepository,
    InMemorySectorCatalog,
)
from org_api.main import app

ADMIN_TOKEN = "token-admin"
READER_TOKEN = "token-leitura"
SCOPED_TOKEN = "token-escopo-setor"
UPDATER_TOKEN = "token-so-substituicao"
INVALID_TOKEN = "token-invalido"
UNAVAILABLE_TOKEN = "token-indisponivel"
PASSWORD_CHANGE_TOKEN = "token-senha-temporaria"

SECTORS = [
    SectorRef("sector-finance", "Financeiro"),
    SectorRef("sector-reception", "Recepção"),
    SectorRef("sector-hr", "Recursos Humanos"),
]


@dataclass
class TypeContractResolver:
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
            return _principal("admin-1", SECTORS_READ, PROPERTY_TYPES_SECTORS_UPDATE)
        if access_token == READER_TOKEN:
            return _principal("reader-1", SECTORS_READ)
        if access_token == UPDATER_TOKEN:
            return _principal("updater-1", PROPERTY_TYPES_SECTORS_UPDATE)
        if access_token == SCOPED_TOKEN:
            return Principal(
                user_id="scoped-1",
                permissions=(
                    GrantedPermission(SECTORS_READ),
                    GrantedPermission(PROPERTY_TYPES_SECTORS_UPDATE, scope="sector"),
                ),
            )

        raise AccessTokenRejectedError


@dataclass
class TypeContractInspector:
    """Bloqueia a retirada dos setores definidos pelo teste."""

    blocked: dict[str, BlockedSector] = field(default_factory=dict)
    pending_invitations: int = 0

    def inspect_removal(self, property_type, sector_ids):  # type: ignore[no-untyped-def]
        del property_type
        return SectorRemovalLinks(
            blocked=tuple(self.blocked[s] for s in sector_ids if s in self.blocked),
            pending_invitations_count=self.pending_invitations,
        )


@dataclass
class TypeContractContext:
    client: TestClient
    resolver: TypeContractResolver
    repository: InMemoryPropertyTypeSectorRepository
    audit: InMemoryAuditTrail
    inspector: TypeContractInspector

    def headers(self, token: str = ADMIN_TOKEN, if_match: str | None = None) -> dict[str, str]:
        headers = {"Authorization": f"Bearer {token}"}
        if if_match is not None:
            headers["If-Match"] = if_match
        return headers

    def replace(self, property_type: str, sector_ids: list[str], if_match: str | None):
        return self.client.put(
            f"/api/v1/property-types/{property_type}/sectors",
            json={"sectorIds": sector_ids},
            headers=self.headers(if_match=if_match),
        )


def _principal(user_id: str, *codes: str) -> Principal:
    return Principal(
        user_id=user_id,
        permissions=tuple(GrantedPermission(code) for code in codes),
    )


def type_contract_context() -> Iterator[TypeContractContext]:
    resolver = TypeContractResolver()
    audit = InMemoryAuditTrail()
    repository = InMemoryPropertyTypeSectorRepository()
    inspector = TypeContractInspector()

    def service() -> PropertyTypeSectorService:
        return PropertyTypeSectorService(
            repository=repository,
            sector_catalog=InMemorySectorCatalog(SECTORS),
            audit_trail=audit,
            cancellations=build_cancellations(audit),
            history_recorder=history_recorder(),
            inspector=inspector,
        )

    app.dependency_overrides[get_permission_resolver] = lambda: resolver
    # Vinculo de quem chama, para o escopo `property` (SPEC-020): stub sem rede.
    app.dependency_overrides[get_official_link_reader] = lambda: OfficialLinkStub()
    app.dependency_overrides[get_audit_trail] = lambda: audit
    app.dependency_overrides[get_property_type_sector_service] = service

    try:
        yield TypeContractContext(
            client=TestClient(app),
            resolver=resolver,
            repository=repository,
            audit=audit,
            inspector=inspector,
        )
    finally:
        app.dependency_overrides.clear()
