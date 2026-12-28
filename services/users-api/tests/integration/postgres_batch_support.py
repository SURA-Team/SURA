"""Apoio dos testes do cancelamento em lote contra um PostgreSQL de verdade (SPEC-010)."""

from __future__ import annotations

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from users_api.application.errors import TemporaryPasswordRevocationUnavailableError
from users_api.application.invitation_batch_cancellation import (
    InvitationBatchCancellationService,
)
from users_api.domain.invitation import (
    BatchCancellation,
    CancellationOrigin,
    CancellationReason,
)
from users_api.domain.invitation_target import InvitationTarget
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    InvitationCancellationModel,
    InvitationEventModel,
    InvitationSendModel,
    UserModel,
    UserOfficialLinkModel,
    create_database_engine,
    create_session_factory,
)
from users_api.infrastructure.postgres_invitation_repository import (
    PostgresInvitationRepository,
)

POSTGRES_URL = os.environ.get("USERS_TEST_POSTGRES_URL")
SERVICE_ROOT = Path(__file__).resolve().parents[2]
ORIGIN = CancellationOrigin("inactivateSector", "sector", "sector-a")
SECTOR_A = InvitationTarget(sector_id="sector-a")

needs_postgres = pytest.mark.skipif(
    not POSTGRES_URL,
    reason="Defina USERS_TEST_POSTGRES_URL para rodar contra um PostgreSQL de verdade.",
)


@dataclass
class Revoker:
    """No lugar da Auth API. `before` roda na chamada, com as transacoes do lote fechadas."""

    before: Callable[[str], None] | None = None
    failing: bool = False
    calls: list[tuple[str, str]] = field(default_factory=list)

    def revoke(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        del correlation_id
        self.calls.append((user_id, idempotency_key))
        if self.before is not None:
            self.before(user_id)
        if self.failing:
            raise TemporaryPasswordRevocationUnavailableError


class PostgresBatch:
    def __init__(self, factory: sessionmaker[Session]) -> None:
        self.factory = factory
        self.repository = PostgresInvitationRepository(factory)
        self.revoker = Revoker()
        self.audit = InMemoryAuditTrail()
        self.service = InvitationBatchCancellationService(
            self.repository, self.revoker, self.audit
        )

    def add(
        self,
        user_id: str,
        status: str = "invited",
        property_id: str = "property-1",
        sector_id: str = "sector-a",
        job_title_id: str = "job-title-a",
        *,
        open_send: bool = False,
    ) -> None:
        sent_at = datetime.now(UTC) - timedelta(hours=1)
        with self.factory.begin() as session:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    invited_by="quem-convidou",
                    created_at=sent_at,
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
            session.add(
                InvitationSendModel(
                    id=f"envio-{user_id}",
                    user_id=user_id,
                    requested_by="quem-convidou",
                    requested_at=sent_at,
                    completed_at=None if open_send else sent_at,
                )
            )

    def cancel(self, *targets: InvitationTarget, key: str = "op-1") -> int:
        cancellation = BatchCancellation(key, CancellationReason.SECTOR_INACTIVATED, ORIGIN)
        return self.service.cancel(cancellation, targets or (SECTOR_A,), "quem-inativou", "corr-1")

    def statuses(self) -> dict[str, str]:
        with self.factory() as session:
            return {user.id: user.status for user in session.scalars(select(UserModel))}

    def records(self) -> list[InvitationCancellationModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(InvitationCancellationModel).order_by(
                        InvitationCancellationModel.user_id
                    )
                )
            )

    def cancelled_events(self) -> list[InvitationEventModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(InvitationEventModel)
                    .where(InvitationEventModel.type == "cancelled")
                    .order_by(InvitationEventModel.user_id)
                )
            )


def _alembic() -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(SERVICE_ROOT / "alembic"))
    return config


@contextmanager
def migrated_batch(monkeypatch: pytest.MonkeyPatch) -> Iterator[PostgresBatch]:
    """Banco criado pelas migrations do Alembic, vazio a cada teste."""

    monkeypatch.setenv("DATABASE_URL", POSTGRES_URL or "")
    command.downgrade(_alembic(), "base")
    command.upgrade(_alembic(), "head")
    engine = create_database_engine(POSTGRES_URL or "")
    try:
        yield PostgresBatch(create_session_factory(engine))
    finally:
        engine.dispose()
        command.downgrade(_alembic(), "base")
