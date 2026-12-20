"""Casos de uso do catalogo de cargos (TASK-ORG-004, ADR-020)."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from org_api.application.aggregates import OMITTED, Omitted, read_aggregate
from org_api.application.errors import (
    DependencyUnavailableError,
    InvalidJobTitleParentError,
    JobTitleAlreadyExistsError,
    JobTitleHasLinkedUsersError,
    JobTitleInUseError,
    JobTitleNotFoundError,
    PermissionDeniedError,
    raise_forbidden_from,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.invitation_cancellation import (
    INACTIVATE_JOB_TITLE,
    InvitationCancellations,
)
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.code_sequence import CodeSequence
from org_api.application.ports.collaborator_aggregates import CollaboratorAggregates
from org_api.application.ports.history_repository import HistoryWriter
from org_api.application.ports.invitation_canceller import CancellationTarget
from org_api.application.ports.job_title_repository import (
    JobTitleQuery,
    JobTitleRemoval,
    JobTitleRepository,
    JobTitleSortBy,
)
from org_api.application.ports.job_title_usage_inspector import (
    JobTitleUsage,
    JobTitleUsageInspector,
    NoJobTitleUsageInspector,
)
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.structure_link_counter import (
    StructureLinkCountUnavailableError,
)
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.history import (
    HistoryEntry,
    job_title_deletion_entries,
    job_title_entries,
    job_title_inactivation_entries,
    job_title_parent_entries,
)
from org_api.domain.job_title import (
    JobTitle,
    JobTitleAlreadyInactiveError,
    JobTitleData,
    JobTitleStatus,
    format_job_title_code,
    normalize_job_title_name,
)
from org_api.domain.operation_impact import OperationImpact
from org_api.domain.permissions import (
    JOB_TITLES_CREATE,
    JOB_TITLES_DELETE,
    JOB_TITLES_READ,
    JOB_TITLES_UPDATE,
    Principal,
)
from org_api.domain.sector import SectorType
from org_api.domain.status_filter import StatusFilter, selected_statuses

JOB_TITLE_RESOURCE_TYPE = "job_title"


# `None` e indisponivel e `OMITTED`, fora do alcance (SPEC-011, D3).
type Figure = int | None | Omitted


@dataclass(frozen=True, slots=True)
class JobTitleIndicators:
    """Numeros do topo da lista, sobre a busca e os filtros, sem a paginacao (FR-011)."""

    active_count: int
    inactive_count: int
    collaborators_count: Figure


@dataclass(frozen=True, slots=True)
class LinkedUser:
    user_id: str
    name: str
    property_name: str | None


@dataclass(frozen=True, slots=True)
class LinkedUsers:
    items: tuple[LinkedUser, ...]
    total_count: int | None


@dataclass(frozen=True, slots=True)
class JobTitleDetail:
    job_title: JobTitle
    collaborators_count: Figure
    properties_count: Figure
    linked_users: LinkedUsers | None | Omitted


@dataclass(frozen=True, slots=True)
class JobTitleListResult:
    """Pagina de cargos no formato de `Pagination` do contrato."""

    items: tuple[JobTitle, ...]
    page: int
    page_size: int
    total_items: int
    total_pages: int
    indicators: JobTitleIndicators
    # Colaboradores por cargo da pagina, ou a situacao deles para todos.
    collaborators: dict[str, int] | None | Omitted


@dataclass(frozen=True, slots=True)
class JobTitleInactivation:
    """Cargo inativado e a quantidade de convites cancelados com ele (SPEC-010, D19)."""

    job_title: JobTitle
    cancelled_invitations_count: int


def _new_job_title_id() -> str:
    return f"job-title-{uuid4()}"


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


class JobTitleService:
    """Orquestra autorizacao, regras, persistencia e auditoria dos cargos."""

    def __init__(
        self,
        repository: JobTitleRepository,
        code_sequence: CodeSequence,
        audit_trail: AuditTrail,
        cancellations: InvitationCancellations,
        history_recorder: HistoryRecorder,
        usage_inspector: JobTitleUsageInspector | None = None,
        sector_job_titles: SectorJobTitleRepository | None = None,
        job_title_id_factory: Callable[[], str] = _new_job_title_id,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
        aggregates: CollaboratorAggregates | None = None,
        properties: PropertyRepository | None = None,
    ) -> None:
        self._repository = repository
        self._code_sequence = code_sequence
        self._audit_trail = audit_trail
        self._cancellations = cancellations
        self._history_recorder = history_recorder
        self._usage_inspector = usage_inspector or NoJobTitleUsageInspector()
        self._sector_job_titles = sector_job_titles
        self._job_title_id_factory = job_title_id_factory
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock
        # Sem eles, os numeros que vem de Usuarios ficam fora da resposta.
        self._aggregates = aggregates
        self._properties = properties

    def create(
        self,
        principal: Principal,
        data: JobTitleData,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """Cadastra um cargo ativo, com nome inedito e codigo gerado (`RN-ORG-106` e `RN-ORG-109`).

        O codigo so e gerado depois das validacoes, para que um nome repetido nao gaste
        um numero da sequencia.
        """

        _require(principal, JOB_TITLES_CREATE)

        if self._repository.get_by_name_key(normalize_job_title_name(data.name)) is not None:
            raise JobTitleAlreadyExistsError

        job_title = JobTitle.new(
            job_title_id=self._job_title_id_factory(),
            code=format_job_title_code(self._code_sequence.next_value()),
            data=data,
            created_at=self._clock(),
        )
        self._repository.save(job_title, self._history_of(principal, job_title.updated_at))
        self._audit(AuditAction.JOB_TITLE_CREATED, job_title, principal, correlation_id)

        return job_title

    def get(self, principal: Principal, job_title_id: str) -> JobTitle:
        """Consulta um cargo, ativo ou inativo (`RN-ORG-167`)."""

        _require(principal, JOB_TITLES_READ)

        return self._get_existing(job_title_id)

    def get_detail(self, principal: Principal, job_title_id: str) -> JobTitleDetail:
        """O cargo com os numeros e a previa de colaboradores (SPEC-011, D1 e D6)."""

        job_title = self.get(principal, job_title_id)
        if self._aggregates is None:
            return JobTitleDetail(job_title, OMITTED, OMITTED, OMITTED)

        aggregates = self._aggregates
        counts = read_aggregate(lambda: aggregates.count_by_job_titles([job_title_id]))
        collaborators: Figure = counts
        properties: Figure = counts
        if counts is not None and counts is not OMITTED:
            collaborators = counts[job_title_id].linked_users_count
            properties = counts[job_title_id].properties_count

        return JobTitleDetail(
            job_title, collaborators, properties, self._linked_users(aggregates, job_title_id)
        )

    def _linked_users(
        self, aggregates: CollaboratorAggregates, job_title_id: str
    ) -> LinkedUsers | None | Omitted:
        preview = read_aggregate(lambda: aggregates.preview_job_title(job_title_id))
        if preview is None or preview is OMITTED:
            return preview

        property_ids = tuple({user.property_id for user in preview.items if user.property_id})
        found = (
            self._properties.get_by_ids(property_ids)
            if self._properties is not None and property_ids
            else {}
        )

        return LinkedUsers(
            items=tuple(
                LinkedUser(
                    user_id=user.user_id,
                    name=user.name,
                    property_name=found[user.property_id].data.name
                    if user.property_id in found
                    else None,
                )
                for user in preview.items
            ),
            total_count=preview.total_count,
        )

    def ancestors(self, principal: Principal, job_title_id: str) -> tuple[JobTitle, ...]:
        """`getJobTitleAncestors`: cargos superiores, do imediato ao topo, sem o proprio.

        Consumo interno do Servico de Usuarios, para as travas do convite e da
        transferencia (ADR-030, TASK-USER-017). Os superiores inativos tambem entram, com
        a situacao: o contrato nao os exclui. Um ciclo, que `updateJobTitleParent` deve
        impedir, interrompe a cadeia em vez de repetir cargos.
        """

        _require(principal, JOB_TITLES_READ)

        current = self._get_existing(job_title_id)
        chain: list[JobTitle] = []
        visited = {current.job_title_id}
        while current.parent_job_title_id is not None:
            parent = self._repository.get_by_id(current.parent_job_title_id)
            if parent is None or parent.job_title_id in visited:
                break
            chain.append(parent)
            visited.add(parent.job_title_id)
            current = parent

        return tuple(chain)

    def list(
        self,
        principal: Principal,
        page: int,
        page_size: int,
        status: StatusFilter | None = None,
        search: str | None = None,
        sort_by: JobTitleSortBy = JobTitleSortBy.NAME,
        descending: bool = False,
        sector_type: SectorType | None = None,
        descendant_of: str | None = None,
    ) -> JobTitleListResult:
        """Lista o catalogo, paginado e ordenado por nome, ascendente, por padrao.

        Sem `status`, so os cargos ativos aparecem; com `inactive`, so os inativos; com
        `all`, ativos e inativos (`RN-ORG-167`, `RN-ORG-168`, `RN-ORG-170` e DEC-012). A busca e por trecho do nome, sem
        diferenciar caixa. Pagina alem da ultima devolve a ultima, como o parametro
        `page` do contrato.

        Com `sector_type`, so entram os cargos listados por pelo menos um setor ativo do
        tipo (TASK-ORG-017): o cargo nao tem tipo proprio e herda o dos setores que o
        listam. Um cargo em setores de dois tipos aparece nos dois filtros, uma vez em
        cada; um cargo que nenhum setor ativo lista nao aparece em nenhum.

        Com `descendant_of`, so entram os cargos abaixo do informado na arvore, em
        qualquer nivel, sem ele (ADR-030, TASK-ORG-057); cargo inexistente devolve pagina
        vazia. Os dois filtros se somam, e o total corresponde ao resultado filtrado.
        """

        _require(principal, JOB_TITLES_READ)

        query = JobTitleQuery(
            statuses=selected_statuses(status, JobTitleStatus),
            search=search.strip() if search and search.strip() else None,
            sort_by=sort_by,
            descending=descending,
            offset=(page - 1) * page_size,
            limit=page_size,
            job_title_ids=_intersect(
                self._job_titles_of(sector_type),
                self._descendants_of(descendant_of),
            ),
        )
        result = self._repository.list_page(query)
        total_pages = math.ceil(result.total_items / page_size)
        effective_page = page

        if total_pages and page > total_pages:
            effective_page = total_pages
            result = self._repository.list_page(
                JobTitleQuery(
                    statuses=query.statuses,
                    search=query.search,
                    sort_by=query.sort_by,
                    descending=query.descending,
                    offset=(total_pages - 1) * page_size,
                    limit=page_size,
                    job_title_ids=query.job_title_ids,
                )
            )

        # Os indicadores contam o resultado inteiro da busca, e nao so a pagina.
        matches = result.items
        if len(matches) < result.total_items:
            matches = self._repository.list_page(
                replace(query, offset=0, limit=result.total_items)
            ).items
        indicators, collaborators = self._indicators(matches)

        return JobTitleListResult(
            items=result.items,
            page=effective_page,
            page_size=page_size,
            total_items=result.total_items,
            total_pages=total_pages,
            indicators=indicators,
            collaborators=collaborators,
        )

    def _indicators(
        self, matches: tuple[JobTitle, ...]
    ) -> tuple[JobTitleIndicators, dict[str, int] | None | Omitted]:
        """Uma consulta a Usuarios para o resultado todo, em blocos de 100 (SPEC-011, D2).

        Cada pessoa tem um so vinculo oficial, e por isso a soma a conta uma vez.
        """

        active = sum(1 for job_title in matches if job_title.is_active)
        collaborators: dict[str, int] | None | Omitted = OMITTED
        total: Figure = OMITTED
        if self._aggregates is not None:
            aggregates = self._aggregates
            ids = [job_title.job_title_id for job_title in matches]
            counts = read_aggregate(
                lambda: aggregates.count_by_job_titles(ids) if ids else {}
            )
            if counts is None or counts is OMITTED:
                collaborators = total = counts
            else:
                collaborators = {key: count.linked_users_count for key, count in counts.items()}
                total = sum(collaborators.values())

        return JobTitleIndicators(active, len(matches) - active, total), collaborators

    def _job_titles_of(self, sector_type: SectorType | None) -> frozenset[str] | None:
        """Base do filtro `sectorType`; sem filtro, None (todos os cargos)."""

        if sector_type is None:
            return None
        if self._sector_job_titles is None:
            return frozenset()

        return self._sector_job_titles.job_titles_of_sector_type(sector_type)

    def _descendants_of(self, job_title_id: str | None) -> frozenset[str] | None:
        """Base do filtro `descendantOf`; sem filtro, None (todos os cargos)."""

        if job_title_id is None:
            return None

        return self._repository.descendant_ids(job_title_id)

    def update_parent(
        self,
        principal: Principal,
        job_title_id: str,
        parent_job_title_id: str | None,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """`updateJobTitleParent`: posiciona o cargo abaixo de outro, ou no topo com None.

        O superior precisa existir, estar ativo e nao ser o proprio cargo; um superior
        que esta abaixo do cargo formaria ciclo (ADR-030). Nome, descricao, situacao,
        vinculos e perfis nao mudam: a arvore so vale para convites e transferencias
        futuros.
        """

        _require(principal, JOB_TITLES_UPDATE)

        current = self._get_existing(job_title_id)
        if parent_job_title_id is not None:
            parent = self._repository.get_by_id(parent_job_title_id)
            if parent_job_title_id == job_title_id or parent is None or not parent.is_active:
                raise InvalidJobTitleParentError

        now = self._clock()
        updated = self._repository.update_parent(
            job_title_id,
            parent_job_title_id,
            updated_at=now,
            history=self._history_recorder.prepare(
                job_title_parent_entries,
                actor_id=principal.user_id or "",
                occurred_at=now,
            ),
        )
        self._audit(
            AuditAction.JOB_TITLE_PARENT_UPDATED,
            updated,
            principal,
            correlation_id,
            metadata={
                "previousParentJobTitleId": current.parent_job_title_id,
                "parentJobTitleId": updated.parent_job_title_id,
            },
        )

        return updated

    def update(
        self,
        principal: Principal,
        job_title_id: str,
        data: JobTitleData,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """Troca o nome e a descricao do cargo, mesmo com ocupantes ativos (`RN-ORG-103`).

        O codigo, a situacao e os vinculos nao mudam (`RN-ORG-104`).
        """

        _require(principal, JOB_TITLES_UPDATE)

        current = self._get_existing(job_title_id)
        owner = self._repository.get_by_name_key(normalize_job_title_name(data.name))
        if owner is not None and owner.job_title_id != current.job_title_id:
            raise JobTitleAlreadyExistsError

        now = self._clock()
        updated = self._repository.update_data(
            job_title_id, data, updated_at=now, history=self._history_of(principal, now)
        )
        self._audit(AuditAction.JOB_TITLE_UPDATED, updated, principal, correlation_id)

        return updated

    def activate(
        self,
        principal: Principal,
        job_title_id: str,
        correlation_id: str | None = None,
    ) -> JobTitle:
        """Reativa um cargo inativo, sem restaurar vinculos antigos (`RN-ORG-83` e `RN-ORG-87`)."""

        _require(principal, JOB_TITLES_UPDATE)

        now = self._clock()
        activated = self._repository.activate(
            job_title_id, updated_at=now, history=self._history_of(principal, now)
        )
        self._audit(AuditAction.JOB_TITLE_ACTIVATED, activated, principal, correlation_id)

        return activated

    def inactivate(
        self,
        principal: Principal,
        job_title_id: str,
        correlation_id: str | None = None,
    ) -> JobTitleInactivation:
        """Inativa o cargo sem ocupantes ativos (`RN-ORG-84`).

        Os convites pendentes e os cargos inferiores nao bloqueiam e vem em
        `details.effects` da recusa (ADR-052); sem impedimento, os convites sao cancelados
        antes da confirmacao (SPEC-010, D1). Os cargos diretamente abaixo passam ao superior
        do inativado, ou ao topo (D7).

        O cargo inativo continua nas listas de cargos dos setores, mas deixa de poder
        ser escolhido (`RN-ORG-98` e `RN-ORG-99`).
        """

        _require(principal, JOB_TITLES_UPDATE)

        now = self._clock()
        # Recusa antes de travar a arvore; o repositorio le o cargo de novo sob a trava.
        self._get_existing(job_title_id).inactivate(updated_at=now)
        cancellation = self._cancellations.start(
            INACTIVATE_JOB_TITLE, job_title_id, principal, correlation_id
        )

        def before_commit() -> None:
            # Na transacao so a contagem do Servico de Usuarios; os cargos abaixo so sao lidos
            # para a resposta da recusa.
            usage = self._inspect_usage(job_title_id)
            if usage.linked_users_count > 0:
                raise JobTitleHasLinkedUsersError(
                    self._inactivation_impact(job_title_id, usage).details
                )
            cancellation.cancel((CancellationTarget(job_title_id=job_title_id),))

        with cancellation.guard():
            removal = self._repository.inactivate(
                job_title_id,
                updated_at=now,
                history=self._history_of(principal, now, job_title_inactivation_entries),
                before_commit=before_commit,
            )
        self._audit(
            AuditAction.JOB_TITLE_INACTIVATED,
            removal.job_title,
            principal,
            correlation_id,
            metadata=_inheritance_metadata(removal) | cancellation.audit_metadata(),
        )

        return JobTitleInactivation(removal.job_title, cancellation.cancelled_count)

    def delete(
        self,
        principal: Principal,
        job_title_id: str,
        correlation_id: str | None = None,
    ) -> None:
        """Exclui de vez um cargo que nunca entrou em uso.

        A exclusao e recusada quando o cargo consta da lista de algum setor ou tem
        ocupantes; para tira-lo de uso, inativa-se o cargo. Regra decidida em
        2026-10-06 e registrada no contrato; diverge da `RN-ORG-96`, que esta em revisao.

        Os cargos diretamente abaixo nao impedem e passam ao superior do excluido, ou ao topo
        (SPEC-010, D7).
        """

        _require(principal, JOB_TITLES_DELETE)

        self._get_existing(job_title_id)

        impact = self.assess_deletion(job_title_id)
        if impact.blocked:
            raise JobTitleInUseError(impact.details)

        now = self._clock()
        removal = self._repository.delete(
            job_title_id,
            updated_at=now,
            history=self._history_of(principal, now, job_title_deletion_entries),
        )
        self._audit(
            AuditAction.JOB_TITLE_DELETED,
            removal.job_title,
            principal,
            correlation_id,
            metadata=_inheritance_metadata(removal),
        )

    def preview_inactivation(self, principal: Principal, job_title_id: str) -> OperationImpact:
        """Consulta previa de `inactivate` (`getJobTitleInactivationImpact`, SPEC-010, D6).

        So leitura e sem trava: a mesma permissao, as mesmas recusas do registro e a mesma
        avaliacao da inativacao, sem cancelar convites nem auditar.
        """

        _require(principal, JOB_TITLES_UPDATE)

        if not self._get_existing(job_title_id).is_active:
            raise JobTitleAlreadyInactiveError

        return self.assess_inactivation(job_title_id)

    def assess_inactivation(self, job_title_id: str) -> OperationImpact:
        """O que impede a inativacao e o que ela cancelaria ou reorganizaria (SPEC-010, D6).

        So os ocupantes ativos impedem (ADR-052). `subordinatesCount` conta os cargos
        diretamente abaixo, ativos ou inativos: os que mudariam de superior (D7). Usada pela
        recusa e pela consulta previa, que conferem antes a permissao, o registro e a
        situacao dele. Sem resposta do Servico de Usuarios, lanca DependencyUnavailableError.
        """

        return self._inactivation_impact(job_title_id, self._inspect_usage(job_title_id))

    def _inactivation_impact(self, job_title_id: str, usage: JobTitleUsage) -> OperationImpact:
        return OperationImpact.assess(
            code=JobTitleHasLinkedUsersError.code,
            blocked=usage.linked_users_count > 0,
            blocking={"linkedUsersCount": usage.linked_users_count},
            effects={
                "pendingInvitationsCount": usage.pending_invitations_count,
                "subordinatesCount": len(self._repository.child_ids(job_title_id)),
            },
        )

    def assess_deletion(self, job_title_id: str) -> OperationImpact:
        """O que impede a exclusao: a lista de algum setor ou os ocupantes (SPEC-010, D9).

        Nao informa efeitos: o convite exige o cargo na lista de um setor, que ja impede.
        Sem resposta do Servico de Usuarios, lanca DependencyUnavailableError.
        """

        usage = self._inspect_usage(job_title_id)

        return OperationImpact.assess(
            code=JobTitleInUseError.code,
            blocked=usage.is_in_use,
            blocking={
                "sectorsCount": usage.sectors_count,
                "linkedUsersCount": usage.linked_users_count,
            },
        )

    def _inspect_usage(self, job_title_id: str) -> JobTitleUsage:
        """Uso do cargo; sem resposta do Servico de Usuarios, a operacao e impedida (503)."""

        try:
            return self._usage_inspector.inspect(job_title_id)
        except StructureLinkCountUnavailableError as exc:
            raise_forbidden_from(exc)
            raise DependencyUnavailableError from exc

    def _history_of(
        self,
        principal: Principal,
        occurred_at: datetime,
        entries: Callable[..., Iterable[HistoryEntry]] = job_title_entries,
    ) -> HistoryWriter:
        """Historico da gravacao do cargo, com o instante gravado nela (SPEC-012, D3 e D5)."""

        return self._history_recorder.prepare(
            entries, actor_id=principal.user_id or "", occurred_at=occurred_at
        )

    def _get_existing(self, job_title_id: str) -> JobTitle:
        job_title = self._repository.get_by_id(job_title_id)

        if job_title is None:
            raise JobTitleNotFoundError

        return job_title

    def _audit(
        self,
        action: AuditAction,
        job_title: JobTitle,
        principal: Principal,
        correlation_id: str | None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Emite o evento de "Alteracoes de cadastro" (ADR-008) depois da gravacao."""

        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=action,
                resource_type=JOB_TITLE_RESOURCE_TYPE,
                resource_id=job_title.job_title_id,
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata=metadata or {},
                created_at=self._clock(),
            )
        )


def _inheritance_metadata(removal: JobTitleRemoval) -> dict[str, Any]:
    """Cargos religados e o superior que herdaram, null no topo (SPEC-010, D13)."""

    return {
        "relinkedJobTitleIds": list(removal.relinked_job_title_ids),
        "inheritedParentJobTitleId": removal.job_title.parent_job_title_id,
    }


def _require(principal: Principal, permission: str) -> None:
    if not principal.has_unrestricted(permission):
        raise PermissionDeniedError(permission)


def _intersect(
    first: frozenset[str] | None,
    second: frozenset[str] | None,
) -> frozenset[str] | None:
    """Soma dois filtros por conjunto de cargos; None quer dizer "sem filtro"."""

    if first is None:
        return second
    if second is None:
        return first

    return first & second
