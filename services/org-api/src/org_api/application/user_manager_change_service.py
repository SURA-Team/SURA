"""Casos de uso das operacoes internas `checkUserPropertyManagerChange` e
`applyUserPropertyManagerChange` (SPEC-013, ADR-040; research D5 e D6).

Chamadas so pelo Servico de Usuarios, na transferencia e na inativacao de usuario, que ja
verificou a permissao da propria operacao (ADR-040, decisao 5). O `check` calcula sem
gravar; o `apply` recalcula, aplica numa transacao e e idempotente pela chave da
operacao.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    PreconditionFailedError,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.property_manager_change_repository import (
    AppliedManagerChange,
    OperationAlreadyRecordedError,
    PropertyManagerChangeRepository,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.property_service import (
    PROPERTY_RESOURCE_TYPE,
    managers_change_metadata,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.user_manager_change import (
    ComputedManagerChange,
    UserManagerChange,
    UserManagerChangeResult,
    compute_user_manager_change,
)


class OperationIdConflictError(Exception):
    """A chave da operacao ja foi usada com outro corpo (HTTP 409, `OPERATION_ID_CONFLICT`)."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


class UserManagerChangeService:
    """Calcula e aplica o efeito da transferencia e da inativacao sobre os responsaveis."""

    def __init__(
        self,
        properties: PropertyRepository,
        changes: PropertyManagerChangeRepository,
        audit_trail: AuditTrail,
        clock: Callable[[], datetime] = _utc_now,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
    ) -> None:
        self._properties = properties
        self._changes = changes
        self._audit_trail = audit_trail
        self._clock = clock
        self._audit_event_id_factory = audit_event_id_factory

    def check(self, change: UserManagerChange) -> UserManagerChangeResult:
        """Efeito calculado, sem gravar nada; os bloqueios saem como erro."""

        return self._compute(change).result

    def apply(
        self,
        operation_id: str,
        change: UserManagerChange,
        correlation_id: str | None = None,
    ) -> UserManagerChangeResult:
        """Aplica o efeito numa transacao e grava o resultado pela chave.

        Repetir com a mesma chave e a mesma operacao (usuario, tipo, origem e destino)
        devolve o resultado gravado, sem aplicar de novo, inclusive na retomada de uma
        inativacao pendente por outra pessoa ou sem `primaryManagers`. Repetir com outra
        operacao e `OPERATION_ID_CONFLICT`. Se uma propriedade mudou entre a leitura e a gravacao,
        nada e aplicado, e a resposta e 503: a chamada pode ser repetida com a mesma chave.

        Cada propriedade alterada tem a versao incrementada e o evento
        `PropertyManagersChanged` com a origem e a chave (research D8). A entrada
        `managersChanged` do historico espera o mecanismo da SPEC-012 (T033).
        """

        request_hash = change.request_hash()
        existing = self._changes.get(operation_id)
        if existing is not None:
            return _replay(existing, request_hash)

        computed = self._compute(change)
        record = AppliedManagerChange(
            operation_id=operation_id,
            user_id=change.user_id,
            kind=change.kind.value,
            request_hash=request_hash,
            result=computed.result.to_dict(),
            created_at=self._clock(),
        )

        try:
            self._changes.apply(record, computed.updated)
        except OperationAlreadyRecordedError:
            recorded = self._changes.get(operation_id)
            if recorded is None:  # pragma: no cover - a chave acabou de ser gravada
                raise DependencyUnavailableError from None
            return _replay(recorded, request_hash)
        except PreconditionFailedError as exc:
            raise DependencyUnavailableError from exc

        self._audit(operation_id, change, computed, correlation_id)

        return computed.result

    def _compute(self, change: UserManagerChange) -> ComputedManagerChange:
        managed = self._properties.list_by_manager(change.user_id)
        destination = (
            self._properties.get_by_id(change.destination_property_id)
            if change.destination_property_id
            else None
        )

        return compute_user_manager_change(change, managed, destination, self._clock())

    def _audit(
        self,
        operation_id: str,
        change: UserManagerChange,
        computed: ComputedManagerChange,
        correlation_id: str | None,
    ) -> None:
        for before, after in zip(computed.previous, computed.updated, strict=True):
            self._audit_trail.record(
                AuditEvent(
                    event_id=self._audit_event_id_factory(),
                    action=AuditAction.PROPERTY_MANAGERS_CHANGED,
                    resource_type=PROPERTY_RESOURCE_TYPE,
                    resource_id=after.property_id,
                    user_id=change.requested_by,
                    correlation_id=correlation_id,
                    metadata=managers_change_metadata(
                        before, after, change.kind.value, operation_id
                    ),
                    created_at=self._clock(),
                )
            )


def _replay(record: AppliedManagerChange, request_hash: str) -> UserManagerChangeResult:
    if record.request_hash != request_hash:
        raise OperationIdConflictError

    return UserManagerChangeResult.from_dict(record.result)
