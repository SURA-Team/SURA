"""Casos de uso dos setores vinculados a um tipo de propriedade (TASK-ORG-002, ADR-017)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyTypeSectorRemovalBlockedError,
    SectorsNotListedError,
    UnknownSectorsError,
    raise_forbidden_from,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.invitation_cancellation import (
    REPLACE_PROPERTY_TYPE_SECTORS,
    InvitationCancellations,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.invitation_canceller import CancellationTarget
from org_api.application.ports.listing import ListSortBy
from org_api.application.ports.property_repository import (
    PropertyQuery,
    PropertyRepository,
)
from org_api.application.ports.property_sector_manager_repository import (
    EndedSectorManagers,
)
from org_api.application.ports.property_type_sector_inspector import (
    BlockedSector,
    NoPropertyTypeSectorInspector,
    PropertyTypeSectorInspector,
    SectorRemovalLinks,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_catalog import SectorCatalog, SectorRef
from org_api.application.ports.sector_link_counter import (
    SectorLinkCountUnavailableError,
)
from org_api.application.sector_manager_endings import record_ended_sector_managers
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.history import (
    HistoryContext,
    HistoryEntry,
    HistoryOrigin,
    HistoryReference,
    ended_sector_managers_entries,
    property_type_sectors_entries,
)
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.permissions import (
    PROPERTY_TYPES_SECTORS_UPDATE,
    SECTORS_READ,
    Principal,
)
from org_api.domain.property import PropertyStatus, PropertyType
from org_api.domain.property_sector_managers import ENDED_SECTOR_REMOVED_FROM_TYPE
from org_api.domain.property_type_sectors import PropertyTypeSectors, unique_in_order

PROPERTY_TYPE_RESOURCE_TYPE = "property_type"


@dataclass(frozen=True, slots=True)
class PropertyTypeSectorsView:
    """Setores do tipo, com nome, e a versao que o cliente reenvia em `If-Match`.

    `cancelled_invitations_count` so e preenchido pela substituicao (SPEC-010, D19).
    """

    property_type: PropertyType
    sectors: tuple[SectorRef, ...]
    version: int
    # So na consulta (SPEC-011, D11); a troca nao traz o numero.
    properties_count: int | None = None
    cancelled_invitations_count: int = 0


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class PropertyTypeSectorService:
    """Orquestra autorizacao, validacao, substituicao atomica e auditoria dos vinculos."""

    def __init__(
        self,
        repository: PropertyTypeSectorRepository,
        sector_catalog: SectorCatalog,
        audit_trail: AuditTrail,
        cancellations: InvitationCancellations,
        history_recorder: HistoryRecorder,
        inspector: PropertyTypeSectorInspector | None = None,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
        properties: PropertyRepository | None = None,
    ) -> None:
        self._repository = repository
        self._sector_catalog = sector_catalog
        self._audit_trail = audit_trail
        self._cancellations = cancellations
        self._history_recorder = history_recorder
        self._inspector = inspector or NoPropertyTypeSectorInspector()
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock
        self._properties = properties

    def get(self, principal: Principal, property_type: PropertyType) -> PropertyTypeSectorsView:
        """Lista vigente do tipo e a versao dela; sem vinculo algum, lista vazia."""

        _require(principal, SECTORS_READ)

        view = self._view(self._repository.get(property_type))

        return replace(view, properties_count=self._count_properties(property_type))

    def _count_properties(self, property_type: PropertyType) -> int | None:
        """Ativas e inativas, do banco de Estrutura (DEC-067 q1); sem Usuarios."""

        if self._properties is None:
            return None

        return sum(
            self._properties.list_page(
                PropertyQuery(
                    status=status,
                    search_text=None,
                    document_digits=None,
                    property_type=property_type,
                    state_codes=None,
                    sort_by=ListSortBy.NAME,
                    descending=False,
                    offset=0,
                    limit=1,
                )
            ).total_items
            for status in PropertyStatus
        )

    def replace(
        self,
        principal: Principal,
        property_type: PropertyType,
        sector_ids: list[str],
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> PropertyTypeSectorsView:
        """Substitui a lista completa de setores do tipo, ou nao muda nada.

        Falha total, sem aplicacao parcial (ADR-017): sem `If-Match` (428), versao
        desatualizada (412), setor inexistente ou inativo (400, TASK-ORG-015),
        retirada de setor com usuarios ativos em propriedade do tipo (409, ADR-052) ou
        retirada de setor com o Servico de Usuarios indisponivel (503, TASK-USER-012). A
        substituicao que so acrescenta setores nao consulta o Servico de Usuarios.
        Repetidos sao tratados como conjunto. O repositorio confere de novo, na
        gravacao, que os setores estao ativos.

        A retirada e conferida com a lista bloqueada, e, sem impedimento, os convites
        pendentes dos setores retirados, nas propriedades do tipo, sao cancelados antes da
        confirmacao (SPEC-010, D1). O tipo sem propriedade nao tem o que cancelar (D21).

        PENDENTE: setor nao autorizado (HTTP 403) depende de a Auth API resolver o escopo
        `sector` (TASK-AUTH-018); ate la, so a permissao irrestrita autoriza.
        """

        _require(principal, PROPERTY_TYPES_SECTORS_UPDATE)

        if expected_version is None:
            raise PreconditionRequiredError

        current = self._repository.get(property_type)
        if current.version != expected_version:
            raise PreconditionFailedError

        wanted = unique_in_order(sector_ids)
        self._ensure_sectors_exist(wanted)
        # A versao conferida sob a trava garante que `current` ainda e a lista gravada.
        removed = current.removed_in(wanted)
        cancellation = self._cancellations.start(
            REPLACE_PROPERTY_TYPE_SECTORS, property_type.value, principal, correlation_id
        )

        def before_commit() -> None:
            if not removed:
                return
            links = self._removal_links(property_type, removed)
            impact = _removal_impact(links)
            if impact.blocked:
                raise PropertyTypeSectorRemovalBlockedError(impact.details)
            # Sem `property_ids`, o alvo valeria para o setor em toda a rede.
            if links.property_ids:
                cancellation.cancel(
                    [
                        CancellationTarget(property_ids=links.property_ids, sector_id=sector_id)
                        for sector_id in removed
                    ]
                )

        # O setor retirado perde os responsaveis nas propriedades do tipo, na mesma
        # transacao, com o motivo `sectorRemovedFromType` (SPEC-009, research D7).
        # Os responsaveis que saem sao lidos antes so para os nomes; valem as listas
        # encerradas na transacao (SPEC-012, D3).
        history = self._history_recorder.prepare(
            _replacement_entries,
            actor_id=principal.user_id or "",
            occurred_at=self._clock(),
            user_ids=self._repository.managers_of_sectors(
                property_type, current.removed_in(wanted)
            ),
        )
        with cancellation.guard():
            replacement = self._repository.replace_with_ended_managers(
                property_type, wanted, expected_version, history, before_commit=before_commit
            )
        self._audit(property_type, principal, correlation_id, cancellation.audit_metadata())
        record_ended_sector_managers(
            self._audit_trail,
            replacement.ended_sector_managers,
            ENDED_SECTOR_REMOVED_FROM_TYPE,
            principal.user_id,
            correlation_id,
            self._audit_event_id_factory,
            self._clock,
        )

        return replace(
            self._view(replacement.sectors),
            cancelled_invitations_count=cancellation.cancelled_count,
        )

    def _ensure_sectors_exist(self, sector_ids: tuple[str, ...]) -> None:
        """So setores cadastrados e ativos entram no vinculo (TASK-ORG-015)."""

        if not sector_ids:
            return

        found = self._sector_catalog.find_by_ids(sector_ids)
        if any(sector_id not in found or not found[sector_id].active for sector_id in sector_ids):
            raise UnknownSectorsError

    def preview_removal(
        self, principal: Principal, property_type: PropertyType, sector_ids: Sequence[str]
    ) -> OperationImpact:
        """Consulta previa da retirada (`getPropertyTypeSectorsRemovalImpact`, SPEC-010, D6).

        So leitura, sem trava e sem `If-Match`: a mesma permissao e a mesma avaliacao de
        `replace`, sem cancelar convites nem auditar. Repetidos sao tratados como conjunto, e
        o setor fora da lista atual e recusado (400).
        """

        _require(principal, PROPERTY_TYPES_SECTORS_UPDATE)

        listed = self._repository.get(property_type).sector_ids
        requested = set(sector_ids)
        if not requested.issubset(listed):
            raise SectorsNotListedError

        # Na ordem da lista, como a substituicao confere os retirados.
        return self.assess_removal(
            property_type, tuple(sector_id for sector_id in listed if sector_id in requested)
        )

    def assess_removal(
        self, property_type: PropertyType, sector_ids: Sequence[str]
    ) -> OperationImpact:
        """O que impede a retirada dos setores e o que ela cancelaria (SPEC-010, D6).

        So os usuarios ativos impedem (ADR-052). O total de convites inclui os das
        propriedades do tipo sem usuarios ativos, que nao aparecem em `sectors`. Usada pela
        recusa e pela consulta previa, que conferem antes a permissao e a lista atual. Sem
        resposta do Servico de Usuarios, lanca DependencyUnavailableError.
        """

        return _removal_impact(self._removal_links(property_type, sector_ids))

    def _removal_links(
        self, property_type: PropertyType, sector_ids: Sequence[str]
    ) -> SectorRemovalLinks:
        try:
            return self._inspector.inspect_removal(property_type, sector_ids)
        except SectorLinkCountUnavailableError as exc:
            # Sem a contagem, a retirada nao e aplicada (fail closed, TASK-USER-012). A
            # recusa do Servico de Usuarios volta como 403 (SPEC-020, D6).
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

    def _view(self, sectors: PropertyTypeSectors) -> PropertyTypeSectorsView:
        """Lista com nome, inclusive o setor vinculado que ficou inativo."""

        found = self._sector_catalog.find_by_ids(sectors.sector_ids) if sectors.sector_ids else {}

        return PropertyTypeSectorsView(
            property_type=sectors.property_type,
            sectors=tuple(found[sector_id] for sector_id in sectors.sector_ids if sector_id in found),
            version=sectors.version,
        )

    def _audit(
        self,
        property_type: PropertyType,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any],
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=AuditAction.PROPERTY_TYPE_SECTORS_REPLACED,
                resource_type=PROPERTY_TYPE_RESOURCE_TYPE,
                resource_id=property_type.value,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata=metadata,
                created_at=self._clock(),
            )
        )


def _removal_impact(links: SectorRemovalLinks) -> OperationImpact:
    return OperationImpact.assess(
        code=PropertyTypeSectorRemovalBlockedError.code,
        blocked=bool(links.blocked),
        blocking={"sectors": _blocked_details(links.blocked)},
        effects={"pendingInvitationsCount": links.pending_invitations_count},
    )


def _replacement_entries(
    context: HistoryContext,
    property_type: PropertyType,
    property_ids: Sequence[str],
    previous: Sequence[HistoryReference],
    current: Sequence[HistoryReference],
    previous_types: Mapping[str, Sequence[PropertyType]],
    ended: Sequence[EndedSectorManagers],
) -> tuple[HistoryEntry, ...]:
    """Os vinculos em cada propriedade e em cada setor, e o fim dos responsaveis (D5 e D6)."""

    return (
        *property_type_sectors_entries(
            context, property_type, property_ids, previous, current, previous_types
        ),
        *ended_sector_managers_entries(context, ended, HistoryOrigin.SECTOR_REMOVED_FROM_TYPE),
    )


def _blocked_details(blocked: tuple[BlockedSector, ...]) -> list[dict[str, object]]:
    return [
        {
            "id": sector.sector_id,
            "name": sector.name,
            "properties": [
                {
                    "id": prop.property_id,
                    "name": prop.name,
                    "linkedUsersCount": prop.linked_users_count,
                    "effects": {"pendingInvitationsCount": prop.pending_invitations_count},
                }
                for prop in sector.properties
            ],
        }
        for sector in blocked
    ]


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)
