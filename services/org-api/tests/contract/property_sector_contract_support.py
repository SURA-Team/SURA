"""Montagem do setor dentro da propriedade nos testes de contrato da SPEC-009.

Cria o setor pelo HTTP, vincula-o ao tipo da propriedade (ADR-017), cadastra a
propriedade e semeia cargos, colaboradores e responsaveis nos dubles de
`property_contract_support`.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from property_contract_support import (
    SECTOR_MANAGERS_TOKEN,
    ContractContext,
    contract_context,
)
from users_api_official_link_stub import REQUESTER_ID, OfficialLinkStub, scope_principal

from org_api.api.dependencies import get_official_link_reader, get_permission_resolver
from org_api.application.history_recorder import NO_HISTORY
from org_api.application.ports.official_link import OfficialLink
from org_api.domain.job_title import JobTitle, JobTitleData
from org_api.domain.permissions import GrantedPermission, Principal
from org_api.domain.property import PropertyType
from org_api.domain.property_sector_managers import SectorManager
from org_api.main import app

ASSIGNED_AT = datetime(2026, 11, 20, 9, 0, tzinfo=UTC)
OTHER_DOCUMENT = "11222333000181"


@dataclass(frozen=True)
class SectorSetup:
    property_id: str
    sector_id: str

    @property
    def detail_url(self) -> str:
        return f"/api/v1/properties/{self.property_id}/sectors/{self.sector_id}"

    @property
    def managers_url(self) -> str:
        return f"{self.detail_url}/managers"

    @property
    def pair(self) -> tuple[str, str]:
        return (self.property_id, self.sector_id)


def create_sector(api: ContractContext, name: str = "Recepção") -> str:
    response = api.client.post(
        "/api/v1/sectors", json={"name": name, "type": "operational"}, headers=api.headers()
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]["id"]


def link_to_type(
    api: ContractContext, *sector_ids: str, property_type: PropertyType = PropertyType.HOTEL
) -> None:
    current = api.type_sectors.get(property_type)
    api.type_sectors.replace(
        property_type, current.sector_ids + sector_ids, expected_version=current.version, history=NO_HISTORY
    )


def setup_sector(api: ContractContext, name: str = "Recepção", **overrides: Any) -> SectorSetup:
    """Setor do tipo hotel e uma propriedade hotel, com o `user-10` como principal."""

    sector_id = create_sector(api, name)
    link_to_type(api, sector_id)
    created = api.create(**overrides)

    return SectorSetup(created["id"], sector_id)


def add_job_title(
    api: ContractContext, sector_id: str, job_title_id: str, name: str, code: str = "CAR-0001"
) -> None:
    api.job_titles.save(JobTitle.new(job_title_id, code, JobTitleData(name=name), ASSIGNED_AT), NO_HISTORY)
    current = api.sector_job_titles.get(sector_id)
    api.sector_job_titles.replace(
        sector_id, current.job_title_ids + (job_title_id,), expected_version=current.version, history=NO_HISTORY
    )


def make_collaborators(api: ContractContext, setup: SectorSetup, *user_ids: str) -> None:
    """Usuarios `active` com vinculo oficial no par, para `sectorCollaborator`."""

    api.managers.sector_collaborators.setdefault(setup.pair, set()).update(user_ids)


def seed_managers(
    api: ContractContext, setup: SectorSetup, *roles: tuple[str, bool]
) -> None:
    """Grava a lista direto no repositorio, como se uma troca anterior a tivesse feito."""

    current = api.sector_managers.get(*setup.pair)
    api.sector_managers.replace(
        setup.property_id,
        setup.sector_id,
        tuple(
            SectorManager(user_id, primary, position, ASSIGNED_AT, "admin-antigo")
            for position, (user_id, primary) in enumerate(roles)
        ),
        expected_version=current.version, history=NO_HISTORY,
    )


def put_managers(
    api: ContractContext,
    setup: SectorSetup,
    managers: Sequence[dict[str, Any]] | None,
    etag: str | None = '"v1"',
    token: str = SECTOR_MANAGERS_TOKEN,
    body: Any = None,
):  # type: ignore[no-untyped-def]
    headers = api.headers(token)
    if etag is not None:
        headers["If-Match"] = etag

    return api.raw_client.put(
        setup.managers_url,
        json=body if body is not None else {"managers": managers},
        headers=headers,
    )


# Escopo `property` (SPEC-020): o perfil vai no lugar do token, como em
# `test_properties_scope_contract.py`. PR e AM tem vinculo na propriedade `own`.


@dataclass
class ScopeResolver:
    permission: str

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        return scope_principal(
            access_token, self.permission, extra=(GrantedPermission("users.links.read"),)
        )


@dataclass
class ScopedSectors:
    ctx: ContractContext
    own: SectorSetup
    other: SectorSetup
    links: OfficialLinkStub


def scoped_sectors(permission: str) -> Iterator[ScopedSectors]:
    context = contract_context()
    ctx = next(context)
    own = setup_sector(ctx)
    other_id = ctx.create(name="Rede Andrade Litoral", document=OTHER_DOCUMENT)["id"]
    other = SectorSetup(other_id, own.sector_id)
    links = OfficialLinkStub(
        links={REQUESTER_ID: OfficialLink(own.property_id, own.sector_id, "jt-recepcionista")}
    )
    app.dependency_overrides[get_permission_resolver] = lambda: ScopeResolver(permission)
    app.dependency_overrides[get_official_link_reader] = lambda: links
    try:
        yield ScopedSectors(ctx, own, other, links)
    finally:
        context.close()
