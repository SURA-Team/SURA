"""Gestao dos convites do contrato de Usuarios (TASK-USER-005, parte 2).

Expiracao ao consultar e historico. Os fakes de Estrutura, da Auth API e do e-mail sao os
da parte 1.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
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
from users_api.domain.audit import AuditAction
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

INVITE_PATH = "/api/v1/users/invitations"
PAST = datetime(2020, 1, 1, 12, 0, tzinfo=UTC)
FUTURE = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)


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
    structure: FakeStructure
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

    structure, issuer, email, audit = FakeStructure(), FakeIssuer(), FakeEmail(), InMemoryAuditTrail()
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
