"""Apoio dos testes de contrato de `cancelPendingInvitations` (SPEC-010)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.api.dependencies import (
    get_audit_trail,
    get_invitation_repository,
    get_permission_resolver,
    get_temporary_password_revoker,
)
from users_api.application.errors import TemporaryPasswordRevocationUnavailableError
from users_api.domain.permissions import Principal
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)
from users_api.main import app

PATH = "/api/v1/users/invitations/pending-cancellations"
# (id, situacao, propriedade, setor, cargo)
USERS = [
    ("u-convidado", "invited", "property-1", "reception", "receptionist"),
    ("u-expirado", "invitation_expired", "property-1", "kitchen", "cook"),
    ("u-outra", "invited", "property-2", "reception", "receptionist"),
    ("u-ativo", "active", "property-1", "reception", "receptionist"),
    ("u-cancelado", "invitation_cancelled", "property-1", "reception", "receptionist"),
]


class Resolver:
    """Todo token e valido, e o usuario nao tem permissao alguma (SPEC-010, D14)."""

    def resolve(self, access_token: str, correlation_id: str | None) -> Principal:
        del access_token, correlation_id
        return Principal((), user_id="quem-inativou")


@dataclass
class Revoker:
    failing: bool = False
    calls: list[tuple[str, str, str | None]] = field(default_factory=list)

    def revoke(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        self.calls.append((user_id, idempotency_key, correlation_id))
        if self.failing:
            raise TemporaryPasswordRevocationUnavailableError


@dataclass
class Api:
    client: TestClient
    factory: sessionmaker[Session]
    revoker: Revoker
    audit: InMemoryAuditTrail

    def cancel(self, **changes: Any) -> Any:
        return self.post(body(**changes))

    def post(self, content: Any, **kwargs: Any) -> Any:
        headers = {"Authorization": "Bearer usuario", "X-Correlation-ID": "corr-1"}
        return self.client.post(PATH, json=content, headers=headers, **kwargs)

    def statuses(self) -> dict[str, str]:
        with self.factory() as session:
            return {user.id: user.status for user in session.scalars(select(UserModel))}


def body(**changes: Any) -> dict[str, Any]:
    return {
        "operationKey": "6f1d2c3e-8a4b-4f0e-9d21-7c5b3a1e9f40",
        "reason": "property_inactivated",
        "origin": {
            "operation": "inactivateProperty",
            "resourceType": "property",
            "resourceId": "property-1",
        },
        "targets": [{"propertyIds": ["property-1"]}],
    } | changes


@contextmanager
def running_api() -> Iterator[Api]:
    engine = create_database_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            UserModel(id=user_id, email=f"{user_id}@exemplo.com", status=status)
            for user_id, status, *_ in USERS
        )
        session.flush()
        session.add_all(
            UserOfficialLinkModel(
                user_id=user_id, property_id=property_id, sector_id=sector, job_title_id=job_title
            )
            for user_id, _, property_id, sector, job_title in USERS
        )

    revoker, audit = Revoker(), InMemoryAuditTrail()
    app.dependency_overrides[get_permission_resolver] = lambda: Resolver()
    app.dependency_overrides[get_invitation_repository] = lambda: PostgresInvitationRepository(
        factory
    )
    app.dependency_overrides[get_temporary_password_revoker] = lambda: revoker
    app.dependency_overrides[get_audit_trail] = lambda: audit
    try:
        yield Api(TestClient(app), factory, revoker, audit)
    finally:
        app.dependency_overrides.clear()
