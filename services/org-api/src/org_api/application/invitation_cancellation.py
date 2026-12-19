"""Cancelamento dos convites pendentes dentro da transacao de cada operacao (SPEC-010, D1).

As tres inativacoes e as duas retiradas chamam o cancelamento por ultimo, no `before_commit`
da gravacao: depois da trava do registro e da avaliacao, e antes da confirmacao. Este modulo
gera a `operationKey`, guarda o resultado para a auditoria e registra a excecao da spec, em que
os convites podem ter sido cancelados sem a estrutura mudar (D13, D22 e D24).
"""

from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    StructureConfirmationError,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.invitation_canceller import (
    CancellationFailure,
    CancellationFailureLog,
    CancellationOutcome,
    CancellationRequest,
    CancellationTarget,
    InvitationCancellationError,
    InvitationCanceller,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.permissions import Principal


@dataclass(frozen=True, slots=True)
class CancellingOperation:
    """Origem e motivo do cancelamento, como na tabela de D3."""

    operation: str
    resource_type: str
    reason: str


INACTIVATE_PROPERTY = CancellingOperation("inactivateProperty", "property", "property_inactivated")
INACTIVATE_SECTOR = CancellingOperation("inactivateSector", "sector", "sector_inactivated")
INACTIVATE_JOB_TITLE = CancellingOperation(
    "inactivateJobTitle", "job_title", "job_title_inactivated"
)
REPLACE_PROPERTY_TYPE_SECTORS = CancellingOperation(
    "replacePropertyTypeSectors", "property_type", "sector_removed_from_property_type"
)
REPLACE_SECTOR_JOB_TITLES = CancellingOperation(
    "replaceSectorJobTitles", "sector", "job_title_removed_from_sector"
)


def _new_operation_key() -> str:
    return str(uuid4())


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class InvitationCancellations:
    """Cria o cancelamento de cada operacao, ligado ao Servico de Usuarios da requisicao."""

    def __init__(
        self,
        canceller: InvitationCanceller,
        audit_trail: AuditTrail,
        failure_log: CancellationFailureLog,
        operation_key_factory: Callable[[], str] = _new_operation_key,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self.canceller = canceller
        self.audit_trail = audit_trail
        self.failure_log = failure_log
        self.operation_key_factory = operation_key_factory
        self.audit_event_id_factory = audit_event_id_factory
        self.clock = clock

    def start(
        self,
        operation: CancellingOperation,
        resource_id: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> OperationCancellation:
        return OperationCancellation(self, operation, resource_id, principal, correlation_id)


class OperationCancellation:
    """Cancelamento de uma operacao, do `before_commit` a auditoria.

    `cancel` roda dentro do `before_commit`, e `guard` envolve a gravacao inteira, para
    distinguir a falha antes do cancelamento da falha da confirmacao, depois dele.
    """

    def __init__(
        self,
        context: InvitationCancellations,
        operation: CancellingOperation,
        resource_id: str,
        principal: Principal,
        correlation_id: str | None,
    ) -> None:
        self._context = context
        self._operation = operation
        self._resource_id = resource_id
        self._principal = principal
        self._correlation_id = correlation_id
        self._operation_key: str | None = None
        self._confirmed = False
        self.cancelled_count = 0

    def cancel(self, targets: Sequence[CancellationTarget]) -> None:
        """Cancela os convites dos alvos; sem alvo algum, nao chama o Servico de Usuarios (D21)."""

        if not targets:
            return

        self._operation_key = self._context.operation_key_factory()
        self.cancelled_count = self._context.canceller.cancel(
            CancellationRequest(
                operation_key=self._operation_key,
                reason=self._operation.reason,
                operation=self._operation.operation,
                resource_type=self._operation.resource_type,
                resource_id=self._resource_id,
                targets=tuple(targets),
            )
        )
        self._confirmed = True

    @contextmanager
    def guard(self) -> Iterator[None]:
        """Trata a falha da gravacao conforme o ponto em que ela aconteceu (D22).

        As recusas e as falhas anteriores ao cancelamento passam como estao.
        """

        try:
            yield
        except InvitationCancellationError as exc:
            if exc.outcome is not None:
                self._report(exc.outcome, exc)
            elif exc.refused:
                self._log(None, exc)
            raise DependencyUnavailableError from exc
        except Exception as exc:
            if not self._confirmed:
                raise
            self._report(CancellationOutcome.CONFIRMED, exc)
            raise StructureConfirmationError from exc

    def audit_metadata(self) -> dict[str, Any]:
        """Campos que a auditoria da operacao ganha (D13).

        Sem chamada ao Servico de Usuarios, nao ha chave, e a quantidade e zero.
        """

        metadata: dict[str, Any] = {"cancelledInvitationsCount": self.cancelled_count}
        if self._operation_key is not None:
            metadata["operationKey"] = self._operation_key

        return metadata

    def _report(self, outcome: CancellationOutcome, exc: Exception) -> None:
        """Log de erro e evento `InvitationCancellationWithoutStructureChange` (D13).

        O log vem antes: e o registro que sobra se a trilha de auditoria tambem falhar.
        """

        self._log(outcome, exc)
        metadata: dict[str, Any] = {
            "operation": self._operation.operation,
            "operationKey": self._operation_key,
            "cancellationOutcome": outcome.value,
        }
        count = self._known_count(outcome, exc)
        if count is not None:
            metadata["cancelledInvitationsCount"] = count
        self._context.audit_trail.record(
            AuditEvent(
                event_id=self._context.audit_event_id_factory(),
                action=AuditAction.INVITATION_CANCELLATION_WITHOUT_STRUCTURE_CHANGE,
                resource_type=self._operation.resource_type,
                resource_id=self._resource_id,
                user_id=self._principal.user_id,
                correlation_id=self._correlation_id,
                success=False,
                metadata=metadata,
                created_at=self._context.clock(),
            )
        )

    def _log(self, outcome: CancellationOutcome | None, exc: Exception) -> None:
        refusal = exc if isinstance(exc, InvitationCancellationError) else None
        self._context.failure_log.record(
            CancellationFailure(
                operation_key=self._operation_key or "",
                operation=self._operation.operation,
                resource_type=self._operation.resource_type,
                resource_id=self._resource_id,
                correlation_id=self._correlation_id,
                outcome=outcome,
                cancelled_invitations_count=self._known_count(outcome, exc),
                status_code=refusal.status_code if refusal else None,
                error_code=refusal.error_code if refusal else None,
                # So o tipo: a mensagem do banco pode trazer os valores da linha.
                error_type=type(exc).__name__ if refusal is None else None,
            )
        )

    def _known_count(self, outcome: CancellationOutcome | None, exc: Exception) -> int | None:
        """Convites que se sabe cancelados; None quando o resultado e desconhecido."""

        if outcome is CancellationOutcome.CONFIRMED:
            return self.cancelled_count
        if outcome is CancellationOutcome.PARTIAL and isinstance(exc, InvitationCancellationError):
            return exc.cancelled_count

        return None
