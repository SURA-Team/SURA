"""Apoio dos testes unitarios do cancelamento em lote (SPEC-010, historia 2)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from users_api.application.errors import TemporaryPasswordRevocationUnavailableError
from users_api.application.invitation_batch_cancellation import (
    InvitationBatchCancellationService,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.invitation import (
    BatchCancellation,
    CancellationOrigin,
    CancellationReason,
    InvitationEventType,
    InvitationRequest,
)
from users_api.domain.invitation_target import InvitationTarget
from users_api.infrastructure.audit_trail import InMemoryAuditTrail
from users_api.infrastructure.database import (
    Base,
    InvitationCancellationModel,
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

START = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)
PROPERTY_INACTIVATED = BatchCancellation(
    "op-1",
    CancellationReason.PROPERTY_INACTIVATED,
    CancellationOrigin("inactivateProperty", "property", "property-1"),
)
PROPERTY_1 = InvitationTarget(property_ids=frozenset({"property-1"}))


@dataclass
class FakeRevoker:
    """`revokeTemporaryPassword`; `before` roda antes de cada chamada, como outra requisicao."""

    failing: set[str] = field(default_factory=set)
    calls: list[tuple[str, str]] = field(default_factory=list)
    before: Callable[[str], None] | None = None

    def revoke(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        del correlation_id
        if self.before is not None:
            self.before(user_id)
        self.calls.append((user_id, idempotency_key))
        if user_id in self.failing:
            raise TemporaryPasswordRevocationUnavailableError


class Batch:
    """Servico com o repositorio em SQLite e um relogio que anda um segundo por leitura."""

    def __init__(self) -> None:
        engine = create_database_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(engine)
        self.factory: sessionmaker[Session] = create_session_factory(engine)
        self.repository = PostgresInvitationRepository(self.factory)
        self.revoker = FakeRevoker()
        self.audit = InMemoryAuditTrail()
        self._now = START
        self.service = InvitationBatchCancellationService(
            self.repository, self.revoker, self.audit, self.now
        )

    def now(self) -> datetime:
        self._now += timedelta(seconds=1)
        return self._now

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
        """Convidado com um envio concluido e, com `open_send`, um reenvio incompleto."""

        sent_at = START - timedelta(hours=2)
        with self.factory.begin() as session:
            session.add(
                UserModel(
                    id=user_id,
                    email=f"{user_id}@exemplo.com",
                    status=status,
                    created_at=sent_at,
                    admission_date=date(2026, 12, 1),
                    invited_by="quem-convidou",
                    invitation_sent_at=sent_at,
                    invitation_expires_at=sent_at + timedelta(hours=24),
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
            session.add(self._send(f"envio-{user_id}", user_id, sent_at, sent_at))
            if open_send:
                session.add(
                    self._send(f"aberto-{user_id}", user_id, START - timedelta(hours=1), None)
                )

    def cancel(
        self,
        *targets: InvitationTarget,
        cancellation: BatchCancellation = PROPERTY_INACTIVATED,
        requested_by: str | None = "quem-inativou",
    ) -> int:
        return self.service.cancel(cancellation, targets or (PROPERTY_1,), requested_by, "corr-1")

    def accept(self, user_id: str) -> None:
        self.set_status(user_id, "registration_pending")

    def set_status(self, user_id: str, status: str) -> None:
        with self.factory.begin() as session:
            user = session.get(UserModel, user_id)
            assert user is not None
            user.status = status

    def resend(self, user_id: str) -> None:
        prepared = self.repository.prepare_resend(user_id, "quem-convidou", self.now())
        now = self.now()
        self.repository.complete(
            prepared.send_id, now, now + timedelta(hours=24), InvitationEventType.RESENT
        )

    def reinvite(self, user_id: str) -> None:
        with self.factory.begin() as session:
            if session.get(RoleModel, "recepcao") is None:
                session.add(RoleModel(code="recepcao", name="Recepção", protected=False))
                session.flush()
                session.add(JobTitleRoleModel(job_title_id="job-title-a", role_code="recepcao"))
        self.repository.prepare(
            InvitationRequest(
                f"{user_id}@exemplo.com", "property-1", "sector-a", "job-title-a", date(2026, 12, 1)
            ),
            "quem-convidou",
            self.now(),
        )

    def cancel_individually(self, user_id: str) -> None:
        started = self.repository.start_cancellation(user_id, "quem-convidou", self.now())
        self.repository.confirm_cancellation(started.cancellation_id, self.now())

    def statuses(self) -> dict[str, str]:
        with self.factory() as session:
            return {user.id: user.status for user in session.scalars(select(UserModel))}

    def records(self, user_id: str | None = None) -> list[InvitationCancellationModel]:
        statement = select(InvitationCancellationModel).order_by(
            InvitationCancellationModel.user_id, InvitationCancellationModel.requested_at
        )
        if user_id is not None:
            statement = statement.where(InvitationCancellationModel.user_id == user_id)
        with self.factory() as session:
            return list(session.scalars(statement))

    def cancelled_events(self, user_id: str) -> list[InvitationEventModel]:
        with self.factory() as session:
            return list(
                session.scalars(
                    select(InvitationEventModel).where(
                        InvitationEventModel.user_id == user_id,
                        InvitationEventModel.type == "cancelled",
                    )
                )
            )

    def send_ids(self, user_id: str) -> set[str]:
        with self.factory() as session:
            return set(
                session.scalars(
                    select(InvitationSendModel.id).where(InvitationSendModel.user_id == user_id)
                )
            )

    def audited(self, action: AuditAction) -> list[AuditEvent]:
        return [event for event in self.audit.events if event.action is action]

    @staticmethod
    def _send(
        send_id: str, user_id: str, requested_at: datetime, completed_at: datetime | None
    ) -> InvitationSendModel:
        return InvitationSendModel(
            id=send_id,
            user_id=user_id,
            requested_by="quem-convidou",
            requested_at=requested_at,
            completed_at=completed_at,
        )
