"""Gestao dos convites do contrato de Usuarios (TASK-USER-005, parte 2).

`listInvitations`, expiracao ao consultar e historico. Os fakes de Estrutura, da Auth API e do e-mail sao os
da parte 1.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from test_invitation_contract import FakeEmail, FakeIssuer, FakeResolver, FakeStructure

from users_api.api.dependencies import (
    get_audit_trail,
    get_download_email_sender,
    get_invitation_repository,
    get_permission_resolver,
    get_structure_directory,
    get_temporary_password_issuer,
)
from users_api.application.ports.invitation import (
    StructureReadDeniedError,
    StructureUnavailableError,
)
from users_api.domain.audit import AuditAction
from users_api.domain.invitation import LinkNames
from users_api.domain.permissions import (
    INVITATIONS_CREATE,
    GrantedPermission,
    Principal,
)
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    InvitationEventModel,
    InvitationSendModel,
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
from users_api.main import app

INVITE_PATH = LIST_PATH = "/api/v1/users/invitations"
PAST = datetime(2020, 1, 1, 12, 0, tzinfo=UTC)
FUTURE = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)


SECTOR_NAMES = {"sector-reception": "Recepção", "sector-kitchen": "Cozinha"}


@dataclass
class Structure(FakeStructure):
    """Acrescenta os nomes do vinculo guardado (`names`)."""

    name_calls: list[tuple] = field(default_factory=list)

    def names(self, property_ids, sector_ids, job_title_ids, access_token, correlation_id):
        ids = (sorted(set(property_ids)), sorted(set(sector_ids)), sorted(set(job_title_ids)))
        self.name_calls.append((*ids, access_token, correlation_id))
        if self.error is not None:
            raise self.error
        return LinkNames(
            {item: "Sede Curitiba" for item in ids[0]},
            {item: SECTOR_NAMES[item] for item in ids[1]},
            {item: "Recepcionista" for item in ids[2]},
        )


class Resolver(FakeResolver):
    """Acrescenta `outro-convidador`, com a permissao sem escopo e outro usuario."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        if access_token == "outro-convidador":
            return Principal((GrantedPermission(INVITATIONS_CREATE),), user_id="user-outro")
        return super().resolve(access_token, correlation_id)


def _invited(
    user_id: str,
    status: str = "invited",
    *,
    inviter: str | None = "user-admin",
    sent_at: datetime | None = datetime(2026, 10, 20, 10, 0, tzinfo=UTC),
    expires_at: datetime | None = FUTURE,
    sector: str = "sector-reception",
) -> list:
    """Convidado com vinculo e, quando `sent_at` existe, o envio concluido."""

    rows: list = [
        UserModel(
            id=user_id,
            email=f"{user_id}@exemplo.com",
            status=status,
            created_at=datetime(2026, 10, 19, 9, 0, tzinfo=UTC),
            admission_date=date(2026, 10, 5),
            invited_by=inviter,
            invitation_sent_at=sent_at,
            invitation_expires_at=expires_at,
        ),
        UserOfficialLinkModel(
            user_id=user_id, property_id="property-1", sector_id=sector, job_title_id="jt-recep"
        ),
    ]
    rows.append(
        InvitationSendModel(
            id=f"send-{user_id}",
            user_id=user_id,
            requested_by=inviter,
            requested_at=datetime(2026, 10, 20, 9, 59, tzinfo=UTC),
            completed_at=sent_at,
            expires_at=expires_at if sent_at else None,
        )
    )
    return rows


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    structure: Structure
    issuer: FakeIssuer
    email: FakeEmail
    audit: InMemoryAuditTrail

    def call(self, method: str, path: str, token: str = "pode-convidar", **kwargs):
        headers = {"Authorization": f"Bearer {token}", "X-Correlation-ID": "corr-1"}
        return self.client.request(method, path, headers=headers, **kwargs)

    def invite(self, email: str = "nova@exemplo.com", token: str = "pode-convidar"):
        body = {
            "email": email,
            "officialLink": {
                "propertyId": "property-1",
                "sectorId": "sector-reception",
                "jobTitleId": "jt-recep",
            },
            "admissionDate": "2026-10-05",
        }
        return self.call("POST", INVITE_PATH, token, json=body)

    def status(self, user_id: str) -> str:
        with self.factory() as session:
            return session.get(UserModel, user_id).status

    def events(self, user_id: str) -> list[InvitationEventModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(InvitationEventModel)
                    .where(InvitationEventModel.user_id == user_id)
                    .order_by(InvitationEventModel.occurred_at)
                )
            )

    def audited(self, action: AuditAction) -> list:
        return [event for event in self.audit.events if event.action is action]


@pytest.fixture
def api() -> Iterator[Api]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                RoleModel(code="recepcao", name="Recepção", protected=False),
                UserModel(
                    id="user-admin",
                    email="ana.prado@exemplo.com",
                    status="active",
                    first_name="Ana",
                    last_name="Prado",
                ),
                UserModel(id="user-outro", email="outro@exemplo.com", status="active"),
            ]
        )
        session.flush()
        session.add(JobTitleRoleModel(job_title_id="jt-recep", role_code="recepcao"))
        session.add_all(
            _invited("conv-1")
            + _invited(
                "conv-2",
                "invitation_expired",
                sent_at=datetime(2026, 10, 18, 10, 0, tzinfo=UTC),
                expires_at=datetime(2026, 10, 19, 10, 0, tzinfo=UTC),
                sector="sector-kitchen",
            )
            + _invited("conv-velho", sent_at=datetime(2019, 12, 31, 12, 0, tzinfo=UTC), expires_at=PAST)
            + _invited("conv-outro", inviter="user-outro")
            + _invited("conv-pendente", sent_at=None, expires_at=None)
            + _invited("conv-canc", "invitation_cancelled")
            + _invited("ativo-convidado", "active")
            + _invited("pend-convidado", "registration_pending")
        )

    structure, issuer, email, audit = Structure(), FakeIssuer(), FakeEmail(), InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: Resolver()
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(factory)
    app.dependency_overrides[get_structure_directory] = lambda: structure
    app.dependency_overrides[get_temporary_password_issuer] = lambda: issuer
    app.dependency_overrides[get_download_email_sender] = lambda: email
    app.dependency_overrides[get_audit_trail] = lambda: audit

    try:
        yield Api(TestClient(app), factory, structure, issuer, email, audit)
    finally:
        app.dependency_overrides.clear()


def _error(response) -> dict:
    return response.json()["error"]


def _ids(response) -> list[str]:
    return [item["id"] for item in response.json()["data"]["items"]]


# Criterio 15 -------------------------------------------------------------------------


def test_lista_inclui_so_os_convites_do_solicitante_convidados_e_expirados(api: Api) -> None:
    response = api.call("GET", LIST_PATH)

    assert response.status_code == 200
    # Do mais recente para o mais antigo. Fora: outro autor, envio nunca concluido,
    # cancelado, ativo e cadastro pendente.
    assert _ids(response) == ["conv-1", "conv-2", "conv-velho"]
    assert response.json()["data"]["pagination"] == {
        "page": 1,
        "pageSize": 20,
        "totalItems": 3,
        "totalPages": 1,
    }


def test_outro_autor_ve_so_os_proprios_convites(api: Api) -> None:
    assert _ids(api.call("GET", LIST_PATH, token="outro-convidador")) == ["conv-outro"]


def test_item_da_lista_e_o_user_do_contrato(api: Api) -> None:
    [first, second, _] = api.call("GET", LIST_PATH).json()["data"]["items"]

    assert first == {
        "id": "conv-1",
        "email": "conv-1@exemplo.com",
        "status": "invited",
        "officialLink": {
            "property": {"id": "property-1", "name": "Sede Curitiba"},
            "sector": {"id": "sector-reception", "name": "Recepção"},
            "jobTitle": {"id": "jt-recep", "name": "Recepcionista"},
        },
        "admissionDate": "2026-10-05",
        "invitation": {
            "invitedBy": {"id": "user-admin", "name": "Ana Prado"},
            "sentAt": "2026-10-20T10:00:00Z",
            "expiresAt": "2030-01-01T12:00:00Z",
        },
        "documentFileIds": [],
        "createdAt": "2026-10-19T09:00:00Z",
    }
    assert (second["status"], second["officialLink"]["sector"]["name"]) == ("invitation_expired", "Cozinha")


def test_filtro_por_situacao(api: Api) -> None:
    response = api.call("GET", LIST_PATH, params={"status": "invitation_expired"})

    # `conv-velho` venceu e foi detectado antes da consulta.
    assert _ids(response) == ["conv-2", "conv-velho"]


def test_pagina_alem_da_ultima_devolve_a_ultima(api: Api) -> None:
    response = api.call("GET", LIST_PATH, params={"page": 9, "pageSize": 2})

    assert _ids(response) == ["conv-velho"]
    assert response.json()["data"]["pagination"] == {
        "page": 2,
        "pageSize": 2,
        "totalItems": 3,
        "totalPages": 2,
    }


@pytest.mark.parametrize(
    ("params", "field_name"),
    [
        ({"pageSize": 101}, "pageSize"),
        ({"page": 0}, "page"),
        ({"status": "invitation_cancelled"}, "status"),
        ({"email": "x"}, "email"),
    ],
    ids=["pageSize-acima-de-100", "page-zero", "situacao-fora-do-filtro", "parametro-desconhecido"],
)
def test_parametro_invalido_retorna_400(api: Api, params: dict, field_name: str) -> None:
    response = api.call("GET", LIST_PATH, params=params)

    assert response.status_code == 400
    assert _error(response) == _error(response) | {"code": "VALIDATION_ERROR", "details": {"field": field_name}}


def test_nomes_sao_buscados_uma_vez_por_id_distinto_com_o_token(api: Api) -> None:
    api.call("GET", LIST_PATH)

    assert api.structure.name_calls == [
        (["property-1"], ["sector-kitchen", "sector-reception"], ["jt-recep"], "pode-convidar", "corr-1")
    ]


def test_lista_vazia_nao_consulta_estrutura(api: Api) -> None:
    response = api.call(
        "GET", LIST_PATH, params={"status": "invitation_expired"}, token="outro-convidador"
    )

    assert response.status_code == 200
    assert response.json()["data"] == {
        "items": [],
        "pagination": {"page": 1, "pageSize": 20, "totalItems": 0, "totalPages": 0},
    }
    assert api.structure.name_calls == []


def test_estrutura_indisponivel_na_lista_retorna_503(api: Api) -> None:
    api.structure.error = StructureUnavailableError()

    response = api.call("GET", LIST_PATH)

    assert response.status_code == 503
    assert _error(response)["code"] == "SERVICE_UNAVAILABLE"


def test_estrutura_recusa_quem_lista_retorna_403(api: Api) -> None:
    api.structure.error = StructureReadDeniedError("structures.jobTitles.read")

    response = api.call("GET", LIST_PATH)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "structures.jobTitles.read"}


@pytest.mark.parametrize("token", ["sem-permissao", "com-escopo"])
def test_lista_sem_permissao_irrestrita_retorna_403(api: Api, token: str) -> None:
    response = api.call("GET", LIST_PATH, token=token)

    assert response.status_code == 403
    assert _error(response)["details"] == {"requiredPermission": "users.invitations.create"}


# Criterio 21 -------------------------------------------------------------------------


def test_convite_vencido_passa_a_expirado_e_e_registrado_uma_unica_vez(api: Api) -> None:
    api.invite("primeira@exemplo.com")
    api.invite("segunda@exemplo.com")

    assert api.status("conv-velho") == "invitation_expired"
    assert [event.type for event in api.events("conv-velho")] == ["expired"]
    [audited] = api.audited(AuditAction.INVITATION_EXPIRED)
    assert (audited.resource_id, audited.user_id, audited.correlation_id) == ("conv-velho", None, "corr-1")
    # Os que ainda valem nao mudam.
    assert api.status("conv-1") == "invited"


def test_convite_vencido_com_envio_pendente_nao_expira(api: Api) -> None:
    with api.factory.begin() as session:
        session.get(UserModel, "conv-velho").invitation_sent_at = PAST
        session.add(
            InvitationSendModel(
                id="send-repeticao", user_id="conv-velho", requested_by="user-admin", requested_at=PAST
            )
        )

    api.invite()

    assert api.status("conv-velho") == "invited"
    assert api.audited(AuditAction.INVITATION_EXPIRED) == []


def test_pedido_sem_permissao_nao_detecta_a_expiracao(api: Api) -> None:
    assert api.invite(token="sem-permissao").status_code == 403

    assert api.status("conv-velho") == "invited"


# Criterio 22 (envio) -----------------------------------------------------------------


def test_envio_concluido_fica_no_historico_sem_a_senha(api: Api) -> None:
    user_id = api.invite().json()["data"]["id"]

    [event] = api.events(user_id)
    assert (event.type, event.actor_id) == ("sent", "user-admin")
    assert set(event.details) == {"sendId", "expiresAt"}


def test_envio_que_falhou_nao_fica_no_historico(api: Api) -> None:
    api.issuer.failing = True

    api.invite()

    with api.factory() as session:
        user_id = session.scalar(select(UserModel.id).where(UserModel.email == "nova@exemplo.com"))
    assert api.events(user_id) == []
