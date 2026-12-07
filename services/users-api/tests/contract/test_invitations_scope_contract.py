"""Escopo do convite e da gestao de convites (SPEC-020, US1; ADR-030; pesquisa D8).

Linhas de `inviteUser` e `listInvitations` da tabela de casos de teste da spec, com os
perfis SE, PR, ST, SV e AM de `scope_support`. Quem convida nos perfis com vinculo e o
`user-p1-recepcao`, com o cargo `jt-recepcionista`. Na arvore de cargos de teste, so o
`jt-auxiliar` fica abaixo dele.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from scope_support import REQUESTER_ID, ScopeResolver, seed_scope_users
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_job_title_hierarchy,
    get_official_link_repository,
    get_permission_resolver,
    get_structure_directory,
    get_temporary_password_issuer,
    get_temporary_password_revoker,
)
from users_api.domain.invitation import LinkNames, NamedRef, OfficialLinkNames
from users_api.domain.permissions import INVITATIONS_CREATE
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    JobTitleRoleModel,
    RoleModel,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.infrastructure.postgres_official_link_repository import (
    PostgresOfficialLinkRepository,
)
from users_api.main import app

INVITATIONS = "/api/v1/users/invitations"
SENT = datetime(2026, 11, 20, 12, 0, tzinfo=UTC)
EXPIRES = datetime(2030, 1, 2, 13, 0, tzinfo=UTC)
TREE = {"jt-auxiliar": ("jt-recepcionista",), "jt-recepcionista": (), "jt-cozinheiro": ()}
# Convites ja enviados por quem consulta, com o vinculo indicado em cada um.
SENT_INVITATIONS = {
    "conv-p1-recepcao": ("property-1", "sector-reception", "jt-auxiliar"),
    "conv-p1-cozinha": ("property-1", "sector-kitchen", "jt-auxiliar"),
    "conv-p2-recepcao": ("property-2", "sector-reception", "jt-auxiliar"),
}


class Structure:
    def resolve_link(self, property_id, sector_id, job_title_id, access_token, correlation_id):
        return OfficialLinkNames(
            NamedRef(property_id, property_id),
            NamedRef(sector_id, sector_id),
            NamedRef(job_title_id, job_title_id),
        )

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        return LinkNames(
            {item: item for item in property_ids},
            {item: item for item in sector_ids},
            {item: item for item in job_title_ids},
            {},
        )


@dataclass
class Hierarchy:
    calls: list[str] = field(default_factory=list)

    def ancestors(self, job_title_id, access_token, correlation_id):
        self.calls.append(job_title_id)
        return TREE.get(job_title_id, ())


class Issuer:
    def issue(self, user_id, idempotency_key, correlation_id):
        return EXPIRES


@dataclass
class Revoker:
    calls: list[str] = field(default_factory=list)

    def revoke(self, user_id, idempotency_key, correlation_id):
        self.calls.append(user_id)


@dataclass
class Api:
    client: TestClient
    hierarchy: Hierarchy
    revoker: Revoker

    def call(self, method: str, path: str, profile: str, **kwargs):
        return self.client.request(
            method, path, headers={"Authorization": f"Bearer {profile}"}, **kwargs
        )


@pytest.fixture
def api() -> Iterator[Api]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    seed_scope_users(factory)
    with factory.begin() as session:
        session.add(RoleModel(code="basico", name="Básico", protected=False))
        session.flush()
        session.add_all(
            JobTitleRoleModel(job_title_id=job_title, role_code="basico") for job_title in TREE
        )
        for user_id, (property_id, sector_id, job_title_id) in SENT_INVITATIONS.items():
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status="invited",
                    invited_by=REQUESTER_ID,
                    invitation_sent_at=SENT,
                    invitation_expires_at=EXPIRES,
                )
            )
            session.flush()
            session.add(
                UserOfficialLinkModel(
                    user_id=user_id,
                    property_id=property_id,
                    sector_id=sector_id,
                    job_title_id=job_title_id,
                )
            )

    hierarchy, revoker = Hierarchy(), Revoker()
    app.dependency_overrides[get_permission_resolver] = lambda: ScopeResolver(INVITATIONS_CREATE)
    app.dependency_overrides[get_invitation_repository] = (
        lambda: PostgresInvitationRepository(factory)
    )
    app.dependency_overrides[get_official_link_repository] = (
        lambda: PostgresOfficialLinkRepository(factory)
    )
    app.dependency_overrides[get_structure_directory] = Structure
    app.dependency_overrides[get_job_title_hierarchy] = lambda: hierarchy
    app.dependency_overrides[get_temporary_password_issuer] = Issuer
    app.dependency_overrides[get_temporary_password_revoker] = lambda: revoker
    app.dependency_overrides[get_audit_trail] = InMemoryAuditTrail
    try:
        yield Api(TestClient(app), hierarchy, revoker)
    finally:
        app.dependency_overrides.clear()


def _invite(api: Api, profile: str, property_id: str, sector_id: str, job_title_id: str):
    body = {
        "email": "novo@exemplo.com",
        "officialLink": {
            "propertyId": property_id,
            "sectorId": sector_id,
            "jobTitleId": job_title_id,
        },
        "admissionDate": "2026-10-05",
    }
    return api.call("POST", INVITATIONS, profile, json=body)


def _assert_forbidden(response) -> None:
    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "FORBIDDEN"
    assert error["details"] == {"requiredPermission": INVITATIONS_CREATE}


@pytest.mark.parametrize(
    "target, allowed",
    [
        # Outra propriedade.
        (("property-2", "sector-reception", "jt-auxiliar"), {"SE", "AM"}),
        # Propria propriedade, outro setor, cargo inferior.
        (("property-1", "sector-kitchen", "jt-auxiliar"), {"SE", "AM", "PR"}),
        # Proprio setor, cargo inferior.
        (("property-1", "sector-reception", "jt-auxiliar"), {"SE", "AM", "PR", "ST"}),
        # Proprio setor, cargo que nao e inferior (ADR-030).
        (("property-1", "sector-reception", "jt-cozinheiro"), {"SE", "AM"}),
    ],
)
@pytest.mark.parametrize("profile", ["SE", "AM", "PR", "ST", "SV"])
def test_ConviteSoNoAlcanceEComCargoInferior(
    api: Api, target: tuple[str, str, str], allowed: set[str], profile: str
) -> None:
    response = _invite(api, profile, *target)

    if profile in allowed:
        assert response.status_code == 201, response.json()
    else:
        _assert_forbidden(response)


@pytest.mark.parametrize("profile", ["SE", "AM"])
def test_ConviteSemEscopoNaoConsultaAArvoreDeCargos(api: Api, profile: str) -> None:
    _invite(api, profile, "property-1", "sector-reception", "jt-cozinheiro")

    assert api.hierarchy.calls == []


def test_ConviteForaDoAlcanceNaoConsultaAArvoreDeCargos(api: Api) -> None:
    _invite(api, "PR", "property-2", "sector-reception", "jt-auxiliar")

    assert api.hierarchy.calls == []


@pytest.mark.parametrize(
    "profile, expected",
    [
        ("SE", ["conv-p1-cozinha", "conv-p1-recepcao", "conv-p2-recepcao"]),
        ("AM", ["conv-p1-cozinha", "conv-p1-recepcao", "conv-p2-recepcao"]),
        ("PR", ["conv-p1-cozinha", "conv-p1-recepcao"]),
        ("ST", ["conv-p1-recepcao"]),
    ],
)
def test_ListaDeConvitesSoNoAlcanceComTotalCoerente(
    api: Api, profile: str, expected: list[str]
) -> None:
    response = api.call("GET", INVITATIONS, profile)

    assert response.status_code == 200
    data = response.json()["data"]
    assert sorted(item["id"] for item in data["items"]) == expected
    assert data["pagination"]["totalItems"] == len(expected)


def test_ListaDeConvitesSemVinculoRetorna403(api: Api) -> None:
    _assert_forbidden(api.call("GET", INVITATIONS, "SV"))


@pytest.mark.parametrize("action", ["resend", "cancel"])
@pytest.mark.parametrize("profile", ["PR", "ST", "SV"])
def test_ConviteForaDoAlcanceNaoEReenviadoNemCancelado(
    api: Api, action: str, profile: str
) -> None:
    # Mesmo para quem convidou (pesquisa, D8).
    response = api.call("POST", f"/api/v1/users/conv-p2-recepcao/invitation/{action}", profile)

    _assert_forbidden(response)
    assert api.revoker.calls == []


@pytest.mark.parametrize("profile", ["PR", "ST"])
def test_ConviteNoAlcanceEReenviado(api: Api, profile: str) -> None:
    response = api.call("POST", "/api/v1/users/conv-p1-recepcao/invitation/resend", profile)

    assert response.status_code == 200


def test_ConviteNoAlcanceECancelado(api: Api) -> None:
    response = api.call("POST", "/api/v1/users/conv-p1-cozinha/invitation/cancel", "PR")

    assert response.status_code == 200
    assert api.revoker.calls == ["conv-p1-cozinha"]
