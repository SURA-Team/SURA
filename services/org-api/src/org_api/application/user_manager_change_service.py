"""Casos de uso das operacoes internas `checkUserPropertyManagerChange` e
`applyUserPropertyManagerChange` (SPEC-013, ADR-040; research D5 e D6).

Chamadas so pelo Servico de Usuarios, na transferencia e na inativacao de usuario, que ja
verificou a permissao da propria operacao (ADR-040, decisao 5). O `check` calcula sem
gravar; o `apply` recalcula, aplica numa transacao e e idempotente pela chave da
operacao.

A SPEC-009 acrescenta a saida do usuario das listas de responsaveis do setor na
propriedade (`sectorEffects`, research D3), gravada na mesma transacao e auditada com o
evento `PropertySectorManagersEnded` (research D10).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    PreconditionFailedError,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.property_manager_change_repository import (
    AppliedManagerChange,
    OperationAlreadyRecordedError,
    PropertyManagerChangeRepository,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
    PropertySectorManagerRepository,
)
from org_api.application.property_service import (
    PROPERTY_RESOURCE_TYPE,
    managers_change_metadata,
)
from org_api.application.sector_manager_endings import record_ended_sector_managers
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.history import (
    HistoryContext,
    HistoryEntry,
    HistoryOrigin,
    ended_sector_managers_entries,
    property_managers_entries,
)
from org_api.domain.property import Property
from org_api.domain.property_sector_managers import (
    ENDED_USER_INACTIVATED,
    ENDED_USER_TRANSFERRED,
    ComputedSectorExit,
    compute_sector_exit,
)
from org_api.domain.user_manager_change import (
    ComputedManagerChange,
    UserManagerChange,
    UserManagerChangeKind,
    UserManagerChangeResult,
    compute_user_manager_change,
)


class OperationIdConflictError(Exception):
    """A chave da operacao ja foi usada com outro corpo (HTTP 409, `OPERATION_ID_CONFLICT`)."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


@dataclass(frozen=True, slots=True)
class _ComputedChange:
    """O efeito nos responsaveis da propriedade, o efeito nas listas do setor e o
    resultado com os dois."""

    managers: ComputedManagerChange
    sectors: ComputedSectorExit
    result: UserManagerChangeResult


class UserManagerChangeService:
    """Calcula e aplica o efeito da transferencia e da inativacao sobre os responsaveis."""

    def __init__(
        self,
        properties: PropertyRepository,
        changes: PropertyManagerChangeRepository,
        audit_trail: AuditTrail,
        history_recorder: HistoryRecorder,
        clock: Callable[[], datetime] = _utc_now,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        sector_managers: PropertySectorManagerRepository | None = None,
    ) -> None:
        self._properties = properties
        self._changes = changes
        self._sector_managers = sector_managers
        self._audit_trail = audit_trail
        self._history_recorder = history_recorder
        self._clock = clock
        self._audit_event_id_factory = audit_event_id_factory

    def check(self, change: UserManagerChange) -> UserManagerChangeResult:
        """Efeito calculado, sem gravar nada; os bloqueios saem como erro."""

        return self._compute(change, self._clock()).result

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
        `PropertyManagersChanged` com a origem e a chave (research D8).

        Cada lista do setor de que o usuario sai tem a versao incrementada, na mesma
        transacao, e o evento `PropertySectorManagersEnded` com a chave (SPEC-009, D3 e
        D10). Se uma lista mudou entre a leitura e a gravacao, tambem e 503.

        O historico de cada propriedade e de cada setor alterado ganha um `managersChanged`,
        tambem na mesma transacao, com a origem e quem pediu a operacao (SPEC-012, D5). A
        repeticao com a mesma chave nao gera item novo.
        """

        request_hash = change.request_hash()
        existing = self._changes.get(operation_id)
        if existing is not None:
            return _replay(existing, request_hash)

        now = self._clock()
        computed = self._compute(change, now)
        record = AppliedManagerChange(
            operation_id=operation_id,
            user_id=change.user_id,
            kind=change.kind.value,
            request_hash=request_hash,
            result=computed.result.to_dict(),
            created_at=now,
        )

        try:
            self._changes.apply(
                record,
                computed.managers.updated,
                self._history_of(change, computed, now),
                computed.sectors.updated,
            )
        except OperationAlreadyRecordedError:
            recorded = self._changes.get(operation_id)
            if recorded is None:  # pragma: no cover - a chave acabou de ser gravada
                raise DependencyUnavailableError from None
            return _replay(recorded, request_hash)
        except PreconditionFailedError as exc:
            raise DependencyUnavailableError from exc

        self._audit(operation_id, change, computed.managers, correlation_id)
        self._audit_sector_exit(operation_id, change, computed.sectors, correlation_id)

        return computed.result

    def _history_of(
        self, change: UserManagerChange, computed: _ComputedChange, occurred_at: datetime
    ) -> HistoryWriter:
        origin = (
            HistoryOrigin.USER_TRANSFERRED
            if change.kind is UserManagerChangeKind.TRANSFER
            else HistoryOrigin.USER_INACTIVATED
        )

        def build(
            context: HistoryContext,
            properties: Sequence[tuple[Property, Property]],
            sector_lists: Sequence[EndedSectorManagers],
        ) -> tuple[HistoryEntry, ...]:
            return (
                *(
                    entry
                    for before, after in properties
                    for entry in property_managers_entries(
                        context,
                        after.property_id,
                        before.data.managers,
                        after.data.managers,
                        origin,
                    )
                ),
                *ended_sector_managers_entries(context, sector_lists, origin),
            )

        return self._history_recorder.prepare(
            build,
            actor_id=change.requested_by,
            occurred_at=occurred_at,
            user_ids=[
                manager.user_id
                for managers in (
                    *(
                        prop.data.managers
                        for prop in (*computed.managers.previous, *computed.managers.updated)
                    ),
                    *(item.managers for item in computed.sectors.previous),
                    *(item.managers for item in computed.sectors.updated),
                )
                for manager in managers
            ],
        )

    def _compute(self, change: UserManagerChange, now: datetime) -> _ComputedChange:
        managed = self._properties.list_by_manager(change.user_id)
        destination = (
            self._properties.get_by_id(change.destination_property_id)
            if change.destination_property_id
            else None
        )
        # Os bloqueios saem daqui, antes do efeito no setor, que nunca bloqueia.
        managers = compute_user_manager_change(change, managed, destination, now)
        lists = (
            self._sector_managers.lists_of_user(change.user_id)
            if self._sector_managers is not None
            else ()
        )
        sectors = compute_sector_exit(change, lists)

        return _ComputedChange(
            managers, sectors, replace(managers.result, sector_effects=sectors.effects)
        )

    def _audit_sector_exit(
        self,
        operation_id: str,
        change: UserManagerChange,
        sectors: ComputedSectorExit,
        correlation_id: str | None,
    ) -> None:
        record_ended_sector_managers(
            self._audit_trail,
            (
                EndedSectorManagers(
                    after.property_id,
                    after.sector_id,
                    before.managers,
                    after.managers,
                    after.version,
                )
                for before, after in zip(sectors.previous, sectors.updated, strict=True)
            ),
            reason=(
                ENDED_USER_TRANSFERRED
                if change.kind is UserManagerChangeKind.TRANSFER
                else ENDED_USER_INACTIVATED
            ),
            user_id=change.requested_by,
            correlation_id=correlation_id,
            event_id_factory=self._audit_event_id_factory,
            clock=self._clock,
            operation_id=operation_id,
        )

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
