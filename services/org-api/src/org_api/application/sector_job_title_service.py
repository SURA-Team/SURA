"""Casos de uso dos cargos vinculados a um setor (TASK-ORG-010, FEAT-ORG-004).

`getSectorJobTitles` e `replaceSectorJobTitles` do contrato de Estrutura Organizacional.
A substituicao troca a lista completa de uma vez, com o controle otimista de
concorrencia do ADR-017.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.aggregates import OMITTED, Omitted, read_aggregate
from org_api.application.errors import (
    DependencyUnavailableError,
    JobTitlesNotListedError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    SectorJobTitleRemovalBlockedError,
    SectorNotFoundError,
    UnknownJobTitlesError,
    raise_forbidden_from,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.invitation_cancellation import (
    REPLACE_SECTOR_JOB_TITLES,
    InvitationCancellations,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.collaborator_aggregates import CollaboratorAggregates
from org_api.application.ports.invitation_canceller import CancellationTarget
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.application.ports.structure_link_counter import (
    StructureLinkCounter,
    StructureLinkCountUnavailableError,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.history import sector_job_titles_entries
from org_api.domain.job_title import JobTitle
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.permissions import SECTOR_JOB_TITLES_UPDATE, SECTORS_READ, Principal
from org_api.domain.property_type_sectors import unique_in_order
from org_api.domain.sector import Sector, SectorAlreadyInactiveError
from org_api.domain.sector_job_titles import SectorJobTitles

SECTOR_RESOURCE_TYPE = "sector"


@dataclass(frozen=True, slots=True)
class SectorJobTitlesView:
    """Cargos do setor, completos, e a versao que o cliente reenvia em `If-Match`.

    `cancelled_invitations_count` so e preenchido pela substituicao (SPEC-010, D19).
    """

    sector_id: str
    job_titles: tuple[JobTitle, ...]
    version: int
    # Colaboradores de cada cargo no setor (SPEC-011); None e indisponivel, e `OMITTED`,
    # fora do alcance ou nao pedido (a resposta da troca nao traz o numero).
    collaborators: dict[str, int] | None | Omitted = OMITTED
    cancelled_invitations_count: int = 0


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class SectorJobTitleService:
    """Orquestra autorizacao, validacao, substituicao atomica e auditoria da lista."""

    def __init__(
        self,
        repository: SectorJobTitleRepository,
        sectors: SectorRepository,
        job_titles: JobTitleRepository,
        audit_trail: AuditTrail,
        link_counter: StructureLinkCounter,
        cancellations: InvitationCancellations,
        history_recorder: HistoryRecorder,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
        aggregates: CollaboratorAggregates | None = None,
    ) -> None:
        self._repository = repository
        self._sectors = sectors
        self._job_titles = job_titles
        self._audit_trail = audit_trail
        self._link_counter = link_counter
        self._cancellations = cancellations
        self._history_recorder = history_recorder
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock
        self._aggregates = aggregates

    def get(self, principal: Principal, sector_id: str) -> SectorJobTitlesView:
        """Lista vigente do setor, ativo ou inativo; sem vinculo algum, lista vazia.

        Exige `structures.sectors.read`, desenho provisorio do contrato, por analogia a
        `getPropertyTypeSectors`.
        """

        _require(principal, SECTORS_READ)
        self._get_sector(sector_id)

        view = self._view(self._repository.get(sector_id))

        return replace(view, collaborators=self._collaborators(view))

    def _collaborators(self, view: SectorJobTitlesView) -> dict[str, int] | None | Omitted:
        """Uma consulta para todos os cargos da lista, filtrada pelo setor (FR-014)."""

        aggregates = self._aggregates
        ids = [job_title.job_title_id for job_title in view.job_titles]
        if aggregates is None or not ids:
            return OMITTED

        return read_aggregate(
            lambda: {
                job_title_id: count.linked_users_count
                for job_title_id, count in aggregates.count_by_job_titles(
                    ids, view.sector_id
                ).items()
            }
        )

    def replace(
        self,
        principal: Principal,
        sector_id: str,
        job_title_ids: list[str],
        expected_version: int | None,
        correlation_id: str | None = None,
    ) -> SectorJobTitlesView:
        """Substitui a lista completa de cargos do setor, ou nao muda nada.

        Falha total, sem aplicacao parcial: sem `If-Match` (428), setor inexistente
        (404), setor inativo (409 `SECTOR_ALREADY_INACTIVE`), versao desatualizada (412),
        cargo inexistente (400), retirada de cargo com ocupantes ativos no setor (409
        `JOB_TITLE_HAS_LINKED_USERS`, `RN-ORG-203`) ou retirada com o Servico de Usuarios
        indisponivel (503). A substituicao que so acrescenta cargos nao consulta o Servico de
        Usuarios (SPEC-010, D10). Repetidos sao tratados como conjunto, e um mesmo cargo pode
        constar da lista de varios setores.

        So o cargo que entra na lista agora precisa estar ativo (400, `RN-ORG-98`: cargo
        inativo nao entra em novos vinculos). O cargo inativado depois de entrar na lista
        pode continuar nela (`RN-ORG-99`), para que a lista do setor continue editavel.

        A retirada e conferida com a lista bloqueada, e, sem impedimento, os convites
        pendentes dos cargos retirados, no setor, sao cancelados antes da confirmacao
        (SPEC-010, D1).
        """

        _require(principal, SECTOR_JOB_TITLES_UPDATE)

        if expected_version is None:
            raise PreconditionRequiredError

        sector = self._get_sector(sector_id)
        if not sector.is_active:
            raise SectorAlreadyInactiveError

        current = self._repository.get(sector_id)
        if current.version != expected_version:
            raise PreconditionFailedError

        wanted = unique_in_order(job_title_ids)
        self._ensure_job_titles_allowed(wanted, kept=set(current.job_title_ids))
        # A versao conferida sob a trava garante que `current` ainda e a lista gravada.
        removed = current.removed_in(wanted)
        cancellation = self._cancellations.start(
            REPLACE_SECTOR_JOB_TITLES, sector_id, principal, correlation_id
        )

        history = self._history_recorder.prepare(
            sector_job_titles_entries,
            actor_id=principal.user_id or "",
            occurred_at=self._clock(),
        )

        def before_commit() -> None:
            if not removed:
                return
            impact = self.assess_removal(sector_id, removed)
            if impact.blocked:
                raise SectorJobTitleRemovalBlockedError(impact.details)
            cancellation.cancel(
                [
                    CancellationTarget(sector_id=sector_id, job_title_id=job_title_id)
                    for job_title_id in removed
                ]
            )

        with cancellation.guard():
            replaced = self._repository.replace(
                sector_id, wanted, expected_version, history, before_commit=before_commit
            )
        self._audit(sector, principal, correlation_id, cancellation.audit_metadata())

        return replace(
            self._view(replaced), cancelled_invitations_count=cancellation.cancelled_count
        )

    def preview_removal(
        self, principal: Principal, sector_id: str, job_title_ids: Sequence[str]
    ) -> OperationImpact:
        """Consulta previa da retirada (`getSectorJobTitlesRemovalImpact`, SPEC-010, D6).

        So leitura, sem trava e sem `If-Match`: a mesma permissao, as mesmas recusas do setor
        e a mesma avaliacao de `replace`, sem cancelar convites nem auditar. Repetidos sao
        tratados como conjunto, e o cargo fora da lista atual e recusado (400).
        """

        _require(principal, SECTOR_JOB_TITLES_UPDATE)

        if not self._get_sector(sector_id).is_active:
            raise SectorAlreadyInactiveError

        listed = self._repository.get(sector_id).job_title_ids
        requested = set(job_title_ids)
        if not requested.issubset(listed):
            raise JobTitlesNotListedError

        # Na ordem da lista, como a substituicao confere os retirados.
        return self.assess_removal(
            sector_id, tuple(item for item in listed if item in requested)
        )

    def assess_removal(self, sector_id: str, job_title_ids: Sequence[str]) -> OperationImpact:
        """O que impede a retirada dos cargos e o que ela cancelaria (SPEC-010, D6).

        So os ocupantes ativos do cargo no setor, em qualquer propriedade, impedem
        (`RN-ORG-203`, ADR-052). O total de convites inclui os dos cargos sem ocupantes, que
        nao aparecem em `jobTitles`. Usada pela recusa e pela consulta previa, que conferem
        antes a permissao, o setor e a lista atual. Sem resposta do Servico de Usuarios,
        lanca DependencyUnavailableError.
        """

        try:
            counts = self._link_counter.count_job_titles(job_title_ids, sector_id)
        except StructureLinkCountUnavailableError as exc:
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

        blocking = {
            job_title_id: count
            for job_title_id, count in counts.items()
            if count.linked_users_count > 0
        }
        # A chave estrangeira da lista garante que todo cargo dela existe no catalogo.
        found = self._job_titles.get_by_ids(tuple(blocking))

        return OperationImpact.assess(
            code=SectorJobTitleRemovalBlockedError.code,
            blocked=bool(blocking),
            blocking={
                "jobTitles": [
                    {
                        "id": job_title_id,
                        "name": found[job_title_id].name,
                        "linkedUsersCount": count.linked_users_count,
                        "effects": {"pendingInvitationsCount": count.pending_invitations_count},
                    }
                    for job_title_id, count in blocking.items()
                ]
            },
            effects={
                "pendingInvitationsCount": sum(
                    count.pending_invitations_count for count in counts.values()
                )
            },
        )

    def _get_sector(self, sector_id: str) -> Sector:
        sector = self._sectors.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError

        return sector

    def _ensure_job_titles_allowed(self, job_title_ids: tuple[str, ...], kept: set[str]) -> None:
        """Todo cargo precisa existir; so o que entra na lista agora precisa estar ativo."""

        found = self._job_titles.get_by_ids(job_title_ids)
        for job_title_id in job_title_ids:
            job_title = found.get(job_title_id)
            if job_title is None:
                raise UnknownJobTitlesError
            if not job_title.is_active and job_title_id not in kept:
                raise UnknownJobTitlesError

    def _view(self, job_titles: SectorJobTitles) -> SectorJobTitlesView:
        return SectorJobTitlesView(
            sector_id=job_titles.sector_id,
            job_titles=resolve_listed_job_titles(self._job_titles, job_titles.job_title_ids),
            version=job_titles.version,
        )

    def _audit(
        self,
        sector: Sector,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any],
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=AuditAction.SECTOR_JOB_TITLES_REPLACED,
                resource_type=SECTOR_RESOURCE_TYPE,
                resource_id=sector.sector_id,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata=metadata,
                created_at=self._clock(),
            )
        )


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)


def resolve_listed_job_titles(
    job_titles: JobTitleRepository, job_title_ids: tuple[str, ...]
) -> tuple[JobTitle, ...]:
    """Cargos completos da lista do setor, na ordem gravada, em uma unica consulta.

    Usada pela consulta e pela substituicao (`getSectorJobTitles` e
    `replaceSectorJobTitles`).
    """

    found = job_titles.get_by_ids(job_title_ids)

    return tuple(found[job_title_id] for job_title_id in job_title_ids if job_title_id in found)
