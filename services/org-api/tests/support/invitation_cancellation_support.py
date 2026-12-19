"""Dubles do cancelamento de convites ao concluir uma operacao (SPEC-010, historia 2)."""

from __future__ import annotations

from itertools import count

from org_api.application.invitation_cancellation import InvitationCancellations
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.invitation_canceller import (
    CancellationFailure,
    CancellationRequest,
)
from org_api.infrastructure.audit import InMemoryAuditTrail


class FakeInvitationCanceller:
    """Guarda os pedidos e devolve `cancelled_count`, ou lanca `error`."""

    def __init__(self, cancelled_count: int = 0) -> None:
        self.cancelled_count = cancelled_count
        self.error: Exception | None = None
        self.requests: list[CancellationRequest] = []

    def cancel(self, request: CancellationRequest) -> int:
        self.requests.append(request)
        if self.error is not None:
            raise self.error

        return self.cancelled_count


class RecordingCancellationFailureLog:
    """Guarda as falhas em vez de escrever na saida."""

    def __init__(self) -> None:
        self.failures: list[CancellationFailure] = []

    def record(self, failure: CancellationFailure) -> None:
        self.failures.append(failure)


def build_cancellations(
    audit: AuditTrail | None = None,
    canceller: FakeInvitationCanceller | None = None,
    failure_log: RecordingCancellationFailureLog | None = None,
) -> InvitationCancellations:
    """Cancelamentos com as chaves `operation-1`, `operation-2` e assim por diante."""

    numbers = count(1)

    return InvitationCancellations(
        canceller=canceller or FakeInvitationCanceller(),
        audit_trail=audit or InMemoryAuditTrail(),
        failure_log=failure_log or RecordingCancellationFailureLog(),
        operation_key_factory=lambda: f"operation-{next(numbers)}",
    )
