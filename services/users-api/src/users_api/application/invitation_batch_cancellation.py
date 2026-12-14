"""Cancelamento em lote dos convites pendentes, pedido por Estrutura Organizacional.

`cancelPendingInvitations` (SPEC-010, D2, D3 e D5; ADR-026). A ordem e a inversa da do
cancelamento individual: a senha temporaria de cada convite e revogada antes de qualquer
mudanca de situacao. Assim, a falha da Auth API responde 503 sem nenhum convite cancelado, e
Estrutura Organizacional pode desfazer a operacao dela.

1. Um registro pendente por convite do alcance, com a chave, o motivo e a origem.
2. A revogacao de cada senha na Auth API, com o `id` do registro como `Idempotency-Key`.
3. `invitation_cancelled` nos convites ainda pendentes. Se algum foi reenviado desde o passo
   1, nada muda: a senha nova precisa de outra revogacao, feita pela repeticao.

Repetir com a mesma chave retoma os registros pendentes e devolve o total da chave. Nao ha
permissao de usuario: quem autoriza e o servico chamador, e o usuario so e o autor registrado.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from users_api.application.errors import TemporaryPasswordRevocationUnavailableError
from users_api.application.ports.audit_trail import AuditTrail
from users_api.application.ports.invitation import (
    InvitationBatchRepository,
    TemporaryPasswordRevoker,
)
from users_api.domain.audit import AuditAction, AuditEvent
from users_api.domain.invitation import BatchCancellation, StartedBatchCancellation
from users_api.domain.invitation_target import InvitationTarget


class InvitationBatchCancellationService:
    def __init__(
        self,
        repository: InvitationBatchRepository,
        revoker: TemporaryPasswordRevoker,
        audit_trail: AuditTrail,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._repository = repository
        self._revoker = revoker
        self._audit_trail = audit_trail
        self._clock = clock or (lambda: datetime.now(UTC))

    def cancel(
        self,
        cancellation: BatchCancellation,
        targets: Sequence[InvitationTarget],
        requested_by: str | None,
        correlation_id: str | None,
    ) -> int:
        """Quantidade de convites cancelados com a chave, somando as chamadas anteriores.

        Lanca OperationKeyConflictError, sem alterar nada, e
        TemporaryPasswordRevocationUnavailableError ou
        InvitationChangedDuringCancellationError, sem mudar nenhuma situacao.
        """

        def record(
            action: AuditAction, item: StartedBatchCancellation, *, success: bool = True
        ) -> None:
            self._audit_trail.record(
                AuditEvent(
                    event_id=str(uuid.uuid4()),
                    action=action,
                    resource_type="user",
                    resource_id=item.user_id,
                    user_id=requested_by,
                    correlation_id=correlation_id,
                    success=success,
                    metadata={
                        "cancellationId": item.cancellation_id,
                        **cancellation.details(),
                    },
                )
            )

        started = self._repository.start_batch_cancellation(
            cancellation, targets, requested_by, self._clock()
        )

        for item in started:
            # Aceito, reenviado ou cancelado desde o passo 1: revogar agora derrubaria a
            # sessao ou a senha nova de quem esta chamada nao cancela.
            if not self._repository.is_unchanged(item):
                continue
            try:
                self._revoker.revoke(item.user_id, item.cancellation_id, correlation_id)
            except TemporaryPasswordRevocationUnavailableError:
                record(AuditAction.TEMPORARY_PASSWORD_REVOKED, item, success=False)
                raise
            # Auditada ja aqui: a senha continua revogada mesmo se o lote falhar adiante.
            record(AuditAction.TEMPORARY_PASSWORD_REVOKED, item)

        result = self._repository.confirm_batch_cancellation(cancellation, started, self._clock())
        for item in result.confirmed:
            record(AuditAction.INVITATION_CANCELLED, item)

        return result.cancelled_count
