"""Casos de uso do setor dentro da propriedade (SPEC-009).

`getPropertySector`, `getPropertySectorManagers` e `replacePropertySectorManagers` do
contrato de Estrutura Organizacional. O setor esta na propriedade porque esta vinculado ao
tipo dela (ADR-017); a lista de responsaveis do par e propria e tem versao propria, que o
`ETag` reflete (research D1 e D2). As regras da lista ficam em
`domain/property_sector_managers.py`.

Os dados das pessoas vem do Servico de Usuarios: contagens em `countSectorUserLinks`,
nomes e conferencia de quem entra em `lookupUsersByIds` (research D4).
"""

from __future__ import annotations

import contextvars
from collections.abc import Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import uuid4

from org_api.application.errors import (
    DependencyUnavailableError,
    PermissionDeniedError,
    PreconditionFailedError,
    PreconditionRequiredError,
    PropertyNotFoundError,
    SectorNotFoundError,
)
from org_api.application.history_recorder import HistoryRecorder
from org_api.application.ports.audit_trail import AuditTrail
from org_api.application.ports.job_title_repository import JobTitleRepository
from org_api.application.ports.official_link import OfficialLinkReader
from org_api.application.ports.property_repository import PropertyRepository
from org_api.application.ports.property_sector_manager_repository import (
    PropertySectorManagerRepository,
)
from org_api.application.ports.property_type_sector_repository import (
    PropertyTypeSectorRepository,
)
from org_api.application.ports.sector_job_title_repository import (
    SectorJobTitleRepository,
)
from org_api.application.ports.sector_link_counter import (
    SectorLinkCount,
    SectorLinkCounter,
    SectorLinkCountUnavailableError,
)
from org_api.application.ports.sector_repository import SectorRepository
from org_api.application.ports.user_lookup import UserLookup, UserLookupUnavailableError
from org_api.application.scope_checks import resolve_property_reach
from org_api.application.sector_job_title_service import resolve_listed_job_titles
from org_api.domain.audit import AuditAction, AuditEvent
from org_api.domain.history import sector_managers_entries
from org_api.domain.job_title import JobTitle
from org_api.domain.permissions import (
    PROPERTIES_READ,
    PROPERTY_SECTOR_MANAGERS_UPDATE,
    Principal,
)
from org_api.domain.property import Property, PropertyAlreadyInactiveError
from org_api.domain.property_managers import OrganizationalReference
from org_api.domain.property_sector_managers import (
    PROPERTY_SECTOR_RESOURCE_TYPE,
    PropertySectorManagers,
    SectorManager,
    SectorManagerRequest,
    SectorManagersInvalidError,
    eligible_sector_manager,
    entering_positions,
    link_status,
    property_sector_resource_id,
    replacement_summary,
    resolve_sector_managers,
    same_sector_managers,
    sector_item_field,
    sector_managers_audit_metadata,
    sector_reference,
)
from org_api.domain.sector import Sector


@dataclass(frozen=True, slots=True)
class PropertySectorManagersView:
    """Lista de responsaveis do par com a referencia que vale e a versao do `ETag`.

    `names` traz o nome de cada pessoa encontrada em `lookupUsersByIds`; sem resposta do
    Servico de Usuarios, fica vazio, e as pessoas saem sem `name`.
    """

    property_id: str
    sector_id: str
    managers: tuple[SectorManager, ...]
    reference: OrganizationalReference
    version: int
    names: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PropertySectorDetailView:
    """Setor dentro da propriedade (`PropertySectorDetail`).

    `collaborators_count` e `link_status` sao None quando o Servico de Usuarios nao
    responde a contagem; a consulta continua respondendo com sucesso.
    """

    property: Property
    sector: Sector
    managers: PropertySectorManagersView
    collaborators_count: int | None
    link_status: str | None
    job_titles: tuple[JobTitle, ...]


@dataclass(frozen=True, slots=True)
class SectorManagersTarget:
    """Par ja conferido para a troca: permissao, existencia e `If-Match` presente.

    So `PropertySectorService.target_for_replace` o cria, para que a troca siga a ordem
    das respostas da pesquisa, D8: a validacao do corpo vem depois de 403, 404 e 428.
    """

    property: Property
    sector: Sector
    expected_version: int


def _new_audit_event_id() -> str:
    return f"audit-{uuid4()}"


def _utc_now() -> datetime:
    return datetime.now(UTC)


def existing_property_sector(
    properties: PropertyRepository,
    sectors: SectorRepository,
    type_sectors: PropertyTypeSectorRepository,
    property_id: str,
    sector_id: str,
) -> tuple[Property, Sector]:
    """A propriedade (404 `PROPERTY_NOT_FOUND`) e o setor do tipo dela (404
    `SECTOR_NOT_FOUND`, tambem para o setor que existe fora do tipo). Quem chama ja conferiu
    o alcance."""

    prop = properties.get_by_id(property_id)
    if prop is None:
        raise PropertyNotFoundError

    sector = sectors.get_by_id(sector_id)
    if sector is None or sector_id not in type_sectors.get(prop.data.type).sector_ids:
        raise SectorNotFoundError

    return prop, sector


class PropertySectorService:
    """Orquestra alcance, existencia, contagens, nomes, troca e auditoria do par."""

    def __init__(
        self,
        properties: PropertyRepository,
        sectors: SectorRepository,
        type_sectors: PropertyTypeSectorRepository,
        sector_managers: PropertySectorManagerRepository,
        sector_job_titles: SectorJobTitleRepository,
        job_titles: JobTitleRepository,
        audit_trail: AuditTrail,
        history_recorder: HistoryRecorder,
        link_counter: SectorLinkCounter | None = None,
        user_lookup: UserLookup | None = None,
        official_links: OfficialLinkReader | None = None,
        audit_event_id_factory: Callable[[], str] = _new_audit_event_id,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._properties = properties
        self._sectors = sectors
        self._type_sectors = type_sectors
        self._sector_managers = sector_managers
        self._sector_job_titles = sector_job_titles
        self._job_titles = job_titles
        self._audit_trail = audit_trail
        self._history_recorder = history_recorder
        self._link_counter = link_counter
        self._user_lookup = user_lookup
        self._official_links = official_links
        self._audit_event_id_factory = audit_event_id_factory
        self._clock = clock

    def get_detail(
        self, principal: Principal, property_id: str, sector_id: str
    ) -> PropertySectorDetailView:
        """`getPropertySector`: situacao, responsaveis, colaboradores ativos e cargos.

        Exige `structures.properties.read` com o alcance da propriedade (research D8).
        A contagem e os nomes sao pedidos em paralelo ao Servico de Usuarios (metas de
        desempenho do plano); sem resposta, a contagem e a situacao saem nulas e os
        responsaveis saem sem nome, e a consulta continua respondendo com sucesso.
        """

        prop, sector = self._existing_in_reach(principal, PROPERTIES_READ, property_id, sector_id)
        current = self._sector_managers.get(property_id, sector_id)
        reference = self._reference(prop, current.managers)

        with ThreadPoolExecutor(max_workers=2) as pool:
            counting = pool.submit(
                contextvars.copy_context().run, self._count_or_none, sector_id, property_id
            )
            naming = pool.submit(
                contextvars.copy_context().run,
                self._names_or_empty,
                _people(current.managers, reference),
            )
            count = counting.result()
            names = naming.result()

        return PropertySectorDetailView(
            property=prop,
            sector=sector,
            managers=PropertySectorManagersView(
                property_id=property_id,
                sector_id=sector_id,
                managers=current.managers,
                reference=reference,
                version=current.version,
                names=names,
            ),
            collaborators_count=count.linked_users_count if count is not None else None,
            link_status=link_status(
                count.linked_users_count if count is not None else None,
                count.pending_invitations_count if count is not None else None,
            ),
            job_titles=resolve_listed_job_titles(
                self._job_titles, self._sector_job_titles.get(sector_id).job_title_ids
            ),
        )

    def get_managers(
        self, principal: Principal, property_id: str, sector_id: str
    ) -> PropertySectorManagersView:
        """`getPropertySectorManagers`: a mesma permissao e o mesmo conteudo de `managers`
        e `reference` de `getPropertySector`, para reler a lista depois de um HTTP 412."""

        prop, _ = self._existing_in_reach(principal, PROPERTIES_READ, property_id, sector_id)

        return self._managers_view(prop, self._sector_managers.get(property_id, sector_id))

    def target_for_replace(
        self,
        principal: Principal,
        property_id: str,
        sector_id: str,
        expected_version: int | None,
    ) -> SectorManagersTarget:
        """Primeira parte da troca: 403, 404 e 428, nesta ordem (research D8).

        Exige `structures.propertySectorManagers.update` com o alcance da propriedade
        (ADR-036). `expected_version` e a versao do `If-Match`; None quando o header nao
        veio.
        """

        prop, sector = self._existing_in_reach(
            principal, PROPERTY_SECTOR_MANAGERS_UPDATE, property_id, sector_id
        )
        if expected_version is None:
            raise PreconditionRequiredError

        return SectorManagersTarget(prop, sector, expected_version)

    def replace(
        self,
        principal: Principal,
        target: SectorManagersTarget,
        requested: Sequence[SectorManagerRequest],
        correlation_id: str | None = None,
    ) -> PropertySectorManagersView:
        """Segunda parte da troca, com o corpo ja validado pelo schema.

        Na ordem da pesquisa, D8: regras da lista (400 `managers` ou
        `managers[<posicao>].userId`), propriedade inativa (409
        `PROPERTY_ALREADY_INACTIVE`), versao desatualizada (412), conferencia de quem entra
        (400 no item) e Servico de Usuarios sem resposta (503). Nada e gravado em nenhuma
        recusa. A mesma lista com o mesmo principal nao gera evento nem nova versao.
        """

        prop = target.property
        property_id = prop.property_id
        sector_id = target.sector.sector_id
        current = self._sector_managers.get(property_id, sector_id)
        now = self._clock()
        managers = resolve_sector_managers(
            requested, current.managers, principal.user_id or "", now
        )

        if prop.is_inactive:
            raise PropertyAlreadyInactiveError
        if current.version != target.expected_version:
            raise PreconditionFailedError

        names = self._ensure_eligible(
            requested,
            current.managers,
            _people(managers, self._reference(prop, managers)),
            property_id,
            sector_id,
        )

        if same_sector_managers(current.managers, managers):
            return self._managers_view(prop, current, names)

        history = self._history_recorder.prepare(
            sector_managers_entries,
            actor_id=principal.user_id or "",
            occurred_at=now,
            user_ids=[manager.user_id for manager in (*current.managers, *managers)],
            known_names=names,
        )
        replaced = self._sector_managers.replace(
            property_id, sector_id, managers, target.expected_version, history
        )
        self._audit_replacement(principal, current, replaced, correlation_id)

        return self._managers_view(prop, replaced, names)

    def _existing_in_reach(
        self, principal: Principal, permission: str, property_id: str, sector_id: str
    ) -> tuple[Property, Sector]:
        """Alcance antes do banco: com escopo, outra propriedade, exista ou nao, e 403
        (DEC-016, q1). Depois, a propriedade (404 `PROPERTY_NOT_FOUND`) e o setor do tipo
        dela (404 `SECTOR_NOT_FOUND`, tambem para o setor que existe fora do tipo)."""

        reach = resolve_property_reach(principal, permission, self._official_links)
        if not reach.covers(property_id):
            raise PermissionDeniedError(permission)

        return existing_property_sector(
            self._properties, self._sectors, self._type_sectors, property_id, sector_id
        )

    def _ensure_eligible(
        self,
        requested: Sequence[SectorManagerRequest],
        current: Iterable[SectorManager],
        people: Sequence[str],
        property_id: str,
        sector_id: str,
    ) -> dict[str, str]:
        """Uma so chamada a `lookupUsersByIds` com o setor, com todos da lista e o principal
        da referencia (`people`), e a conferencia so de quem entra (research D4; DEC-058,
        q2). Quem entra e nao volta, nao esta `active` ou nao e colaborador do setor ali e
        recusado no item, sem o valor. Sem resposta, 503 e nada e gravado quando alguem
        entra; sem ninguem entrando, a troca segue sem os nomes (caso de borda da spec).

        Devolve os nomes encontrados, que a resposta reaproveita sem nova chamada.
        """

        positions = entering_positions(requested, current)
        user_ids = list(dict.fromkeys([*(user_id for _, user_id in positions), *people]))
        if not user_ids:
            return {}
        if self._user_lookup is None:
            if positions:
                raise DependencyUnavailableError
            return {}

        try:
            found = self._user_lookup.lookup(user_ids, property_id, sector_id)
        except UserLookupUnavailableError as exc:
            if positions:
                raise DependencyUnavailableError from exc
            return {}

        for position, user_id in positions:
            item = found.get(user_id)
            if item is None or not eligible_sector_manager(item.status, item.sector_collaborator):
                raise SectorManagersInvalidError(sector_item_field(position))

        return {user_id: item.name for user_id, item in found.items() if item.name}

    def _managers_view(
        self,
        prop: Property,
        current: PropertySectorManagers,
        known_names: Mapping[str, str] | None = None,
    ) -> PropertySectorManagersView:
        reference = self._reference(prop, current.managers)

        return PropertySectorManagersView(
            property_id=current.property_id,
            sector_id=current.sector_id,
            managers=current.managers,
            reference=reference,
            version=current.version,
            names=self._names_or_empty(_people(current.managers, reference), known_names),
        )

    @staticmethod
    def _reference(
        prop: Property, managers: Sequence[SectorManager]
    ) -> OrganizationalReference:
        return sector_reference(not prop.is_inactive, prop.data.managers, managers)

    def _count_or_none(self, sector_id: str, property_id: str) -> SectorLinkCount | None:
        if self._link_counter is None:
            return None

        try:
            counts = self._link_counter.count([sector_id], [property_id])
        except SectorLinkCountUnavailableError:
            return None

        return counts.get((sector_id, property_id))

    def _names_or_empty(
        self, user_ids: Sequence[str], known_names: Mapping[str, str] | None = None
    ) -> dict[str, str]:
        """Nomes em `lookupUsersByIds`, sem o setor; o usuario volta em qualquer situacao.

        Quem ja tem nome na mesma requisicao nao e consultado de novo. Sem resposta, as
        pessoas saem sem nome, e a resposta segue (caso de borda da spec).
        """

        names = dict(known_names or {})
        missing = [user_id for user_id in dict.fromkeys(user_ids) if user_id not in names]
        if not missing or self._user_lookup is None:
            return names

        try:
            found = self._user_lookup.lookup(missing)
        except UserLookupUnavailableError:
            return names

        names.update({user_id: item.name for user_id, item in found.items() if item.name})

        return names

    def _audit_replacement(
        self,
        principal: Principal,
        previous: PropertySectorManagers,
        replaced: PropertySectorManagers,
        correlation_id: str | None,
    ) -> None:
        """Evento `PropertySectorManagersReplaced` (research D10): so identificadores."""

        self._audit_trail.record(
            AuditEvent(
                event_id=self._audit_event_id_factory(),
                action=AuditAction.PROPERTY_SECTOR_MANAGERS_REPLACED,
                resource_type=PROPERTY_SECTOR_RESOURCE_TYPE,
                resource_id=property_sector_resource_id(
                    replaced.property_id, replaced.sector_id
                ),
                user_id=principal.user_id,
                correlation_id=correlation_id,
                metadata=sector_managers_audit_metadata(
                    replaced.property_id,
                    replaced.sector_id,
                    replacement_summary(previous.managers, replaced.managers),
                    replaced.version,
                ),
                created_at=self._clock(),
            )
        )


def _people(
    managers: Iterable[SectorManager], reference: OrganizationalReference
) -> list[str]:
    """Quem precisa de nome na resposta: os responsaveis e o principal da referencia."""

    ids = [manager.user_id for manager in managers]
    if reference.manager_id is not None:
        ids.append(reference.manager_id)

    return ids
