"""Regras da lista de responsaveis do setor na propriedade (SPEC-009, D2, D3 e D7).

O setor tem de 0 a 5 responsaveis em cada propriedade (DOC-068, q7). Com dois ou mais,
ha exatamente um principal (`RN-ORG-43` e `RN-ORG-45`); um unico responsavel e sempre o
principal (`RN-ORG-44`), e o servidor nunca promove um adicional por conta propria
(`RN-ORG-38` e `RN-ORG-47`). Sem responsavel especifico, vale o principal da propriedade
(`RN-ORG-46` e `RN-ORG-48`). As regras estao nas tabelas do `data-model.md` da spec.

Os dados das pessoas ficam no Servico de Usuarios: aqui so o identificador (ADR-001).
Funcoes puras, sem banco nem HTTP.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime

from org_api.domain.property_managers import (
    OrganizationalReference,
    PropertyManagerAssignment,
    organizational_reference,
)
from org_api.domain.user_manager_change import (
    CHANGE_ENDED,
    SectorManagerChangeEffect,
    UserManagerChange,
    UserManagerChangeKind,
)

MAX_SECTOR_MANAGERS = 5
SECTOR_MANAGERS_FIELD = "managers"
# O par sem linha de versao tem a versao 1; a primeira troca grava a 2 (research D2).
FIRST_VERSION = 1

LINK_WITH_COLLABORATORS = "withCollaborators"
LINK_WITHOUT_COLLABORATORS = "withoutCollaborators"

# Motivos do evento `PropertySectorManagersEnded` (research D10).
ENDED_USER_TRANSFERRED = "userTransferred"
ENDED_USER_INACTIVATED = "userInactivated"
ENDED_PROPERTY_INACTIVATED = "propertyInactivated"
ENDED_SECTOR_REMOVED_FROM_TYPE = "sectorRemovedFromType"


@dataclass(frozen=True, slots=True)
class SectorManager:
    """Responsavel gravado do setor na propriedade.

    `position` e a ordem enviada na troca; `assigned_at` e `assigned_by` sao o inicio e o
    autor da responsabilidade (`RN-ORG-54`), mantidos enquanto a pessoa continua na lista.
    """

    user_id: str
    primary: bool
    position: int
    assigned_at: datetime
    assigned_by: str


@dataclass(frozen=True, slots=True)
class PropertySectorManagers:
    """Lista vigente de um par propriedade e setor, com a versao que o `ETag` reflete."""

    property_id: str
    sector_id: str
    managers: tuple[SectorManager, ...]
    version: int

    @classmethod
    def empty(cls, property_id: str, sector_id: str) -> PropertySectorManagers:
        return cls(property_id, sector_id, (), FIRST_VERSION)


@dataclass(frozen=True, slots=True)
class SectorManagerRequest:
    """Item de `PropertySectorManagersInput`; `primary` falso tambem representa o omitido."""

    user_id: str
    primary: bool = False


class SectorManagersInvalidError(Exception):
    """Lista recusada (HTTP 400, `VALIDATION_ERROR`, sem o valor). `field` e `managers` ou
    `managers[<posicao>].userId`."""

    def __init__(self, field: str = SECTOR_MANAGERS_FIELD) -> None:
        super().__init__(field)
        self.field = field


def sector_item_field(position: int) -> str:
    """`details.field` de um item, com a posicao contada a partir de zero."""

    return f"{SECTOR_MANAGERS_FIELD}[{position}].userId"


def resolve_sector_managers(
    requested: Sequence[SectorManagerRequest],
    current: Iterable[SectorManager],
    requested_by: str,
    now: datetime,
) -> tuple[SectorManager, ...]:
    """Valida a lista pedida e devolve a que sera gravada, com o principal primeiro.

    Recusas, na ordem da tabela "Troca": mais de 5 itens, `userId` repetido e, com dois ou
    mais, nenhum ou mais de um principal. Quem ja era responsavel mantem o inicio e o
    autor; quem entra comeca em `now`, por `requested_by`.
    """

    if len(requested) > MAX_SECTOR_MANAGERS:
        raise SectorManagersInvalidError

    seen: set[str] = set()
    for position, item in enumerate(requested):
        if item.user_id in seen:
            raise SectorManagersInvalidError(sector_item_field(position))
        seen.add(item.user_id)

    single = len(requested) == 1
    if len(requested) > 1 and sum(1 for item in requested if item.primary) != 1:
        raise SectorManagersInvalidError

    kept = {manager.user_id: manager for manager in current}

    return order_sector_managers(
        SectorManager(
            user_id=item.user_id,
            primary=single or item.primary,
            position=position,
            assigned_at=kept[item.user_id].assigned_at if item.user_id in kept else now,
            assigned_by=kept[item.user_id].assigned_by if item.user_id in kept else requested_by,
        )
        for position, item in enumerate(requested)
    )


def order_sector_managers(managers: Iterable[SectorManager]) -> tuple[SectorManager, ...]:
    """Principal primeiro; depois a posicao enviada na troca (`data-model.md`)."""

    return tuple(
        sorted(managers, key=lambda manager: (not manager.primary, manager.position, manager.user_id))
    )


def entering_positions(
    requested: Sequence[SectorManagerRequest], current: Iterable[SectorManager]
) -> tuple[tuple[int, str], ...]:
    """Posicao e usuario de quem entra na lista: so eles sao conferidos no Servico de
    Usuarios; quem ja era responsavel e continua nao e consultado (research D4)."""

    current_ids = {manager.user_id for manager in current}

    return tuple(
        (position, item.user_id)
        for position, item in enumerate(requested)
        if item.user_id not in current_ids
    )


def same_sector_managers(left: Iterable[SectorManager], right: Iterable[SectorManager]) -> bool:
    """Mesma lista e mesmo principal: a troca nao gera evento nem nova versao (D10)."""

    return _roles(left) == _roles(right)


def _roles(managers: Iterable[SectorManager]) -> dict[str, bool]:
    return {manager.user_id: manager.primary for manager in managers}


def primary_sector_manager(managers: Iterable[SectorManager]) -> SectorManager | None:
    return next((manager for manager in managers if manager.primary), None)


@dataclass(frozen=True, slots=True)
class SectorManagersChange:
    """O que mudou numa lista, para o evento de auditoria (research D10): so identificadores."""

    added_user_ids: tuple[str, ...]
    removed_user_ids: tuple[str, ...]
    previous_primary_id: str | None
    new_primary_id: str | None


def replacement_summary(
    previous: Sequence[SectorManager], current: Sequence[SectorManager]
) -> SectorManagersChange:
    previous_ids = [manager.user_id for manager in previous]
    current_ids = [manager.user_id for manager in current]
    previous_primary = primary_sector_manager(previous)
    new_primary = primary_sector_manager(current)

    return SectorManagersChange(
        added_user_ids=tuple(user_id for user_id in current_ids if user_id not in previous_ids),
        removed_user_ids=tuple(user_id for user_id in previous_ids if user_id not in current_ids),
        previous_primary_id=previous_primary.user_id if previous_primary is not None else None,
        new_primary_id=new_primary.user_id if new_primary is not None else None,
    )


def remove_user(managers: Sequence[SectorManager], user_id: str) -> tuple[SectorManager, ...]:
    """Retira o usuario e aplica a tabela "Encerramento automatico" (D3 e D7).

    Se o principal saiu e resta um, ele vira o principal (`RN-ORG-44`); se restam dois ou
    mais, a lista fica sem principal ate a proxima troca (`RN-ORG-47`); se saiu um
    adicional, o principal continua; se todos sairam, a lista fica vazia (`RN-ORG-48`).
    """

    remaining = [manager for manager in managers if manager.user_id != user_id]
    if len(remaining) == 1 and not remaining[0].primary:
        remaining = [replace(remaining[0], primary=True)]

    return order_sector_managers(remaining)


def sector_lists_to_leave(
    kind: UserManagerChangeKind,
    destination_property_id: str | None,
    destination_sector_id: str | None,
    lists: Iterable[tuple[str, str]],
) -> tuple[tuple[str, str], ...]:
    """Pares (propriedade, setor) de que o usuario sai (tabela "Efeito da transferencia e da
    inativacao"): todos na inativacao (`RN-ORG-111`); na transferencia, todos menos o par de
    destino, se ele ja estiver nela (ADR-036, item 4); sem setor de destino, todos."""

    keep = (
        (destination_property_id, destination_sector_id)
        if kind is UserManagerChangeKind.TRANSFER and destination_sector_id is not None
        else None
    )

    return tuple(pair for pair in lists if pair != keep)


@dataclass(frozen=True, slots=True)
class ComputedSectorExit:
    """Saida do usuario das listas do setor: as linhas de `sectorEffects` e as listas
    antes e depois, com a versao nova, ainda nao gravadas (research D3)."""

    effects: tuple[SectorManagerChangeEffect, ...]
    previous: tuple[PropertySectorManagers, ...]
    updated: tuple[PropertySectorManagers, ...]


def compute_sector_exit(
    change: UserManagerChange, lists: Iterable[PropertySectorManagers]
) -> ComputedSectorExit:
    """Calcula de que listas o usuario sai e como cada uma fica, sem gravar.

    `lists` sao as listas em que o usuario esta. As listas de que ele sai seguem
    `sector_lists_to_leave`; cada uma segue `remove_user` e tem a versao incrementada.
    `newPrimaryUserId` vem quando outra pessoa passa a principal (`RN-ORG-44`). Nunca
    recusa: o efeito no setor nao bloqueia a transferencia nem a inativacao.
    """

    by_pair = {(item.property_id, item.sector_id): item for item in lists}
    leaving = sector_lists_to_leave(
        change.kind, change.destination_property_id, change.destination_sector_id, by_pair
    )
    effects: list[SectorManagerChangeEffect] = []
    previous: list[PropertySectorManagers] = []
    updated: list[PropertySectorManagers] = []

    for pair in leaving:
        item = by_pair[pair]
        remaining = remove_user(item.managers, change.user_id)
        before = primary_sector_manager(item.managers)
        after = primary_sector_manager(remaining)
        promoted = after is not None and (before is None or after.user_id != before.user_id)
        previous.append(item)
        updated.append(replace(item, managers=remaining, version=item.version + 1))
        effects.append(
            SectorManagerChangeEffect(
                item.property_id,
                item.sector_id,
                CHANGE_ENDED,
                after.user_id if promoted and after is not None else None,
            )
        )

    return ComputedSectorExit(tuple(effects), tuple(previous), tuple(updated))


def sector_reference(
    property_active: bool,
    property_managers: Iterable[PropertyManagerAssignment],
    sector_managers: Iterable[SectorManager],
) -> OrganizationalReference:
    """`reference` de `getPropertySector` e `getPropertySectorManagers`.

    O principal do setor quando houver; senao, o principal da propriedade (lista vazia ou
    sem principal). Na propriedade inativa nao ha responsavel a citar (`RN-ORG-21`).
    """

    if not property_active:
        return organizational_reference(())

    return organizational_reference(
        property_managers,
        tuple(
            PropertyManagerAssignment(manager.user_id, primary=manager.primary)
            for manager in sector_managers
        ),
    )


def link_status(linked_users: int | None, pending_invitations: int | None) -> str | None:
    """`withCollaborators` com colaborador ou convite pendente no par; nulo sem a contagem."""

    if linked_users is None or pending_invitations is None:
        return None

    if linked_users + pending_invitations > 0:
        return LINK_WITH_COLLABORATORS

    return LINK_WITHOUT_COLLABORATORS


PROPERTY_SECTOR_RESOURCE_TYPE = "propertySector"
# Situacao do usuario que pode entrar na lista (`status` de `lookupUsersByIds`).
ELIGIBLE_USER_STATUS = "active"


def eligible_sector_manager(status: str | None, sector_collaborator: bool | None) -> bool:
    """So o colaborador do setor naquela propriedade pode ser responsavel (DOC-068, q8, e
    `RN-ORG-51`): o usuario `active` com vinculo oficial no par (ADR-036, item 3)."""

    return status == ELIGIBLE_USER_STATUS and sector_collaborator is True


def property_sector_resource_id(property_id: str, sector_id: str) -> str:
    """Identificador do par nos eventos de auditoria, no formato do caminho da rota."""

    return f"{property_id}/{sector_id}"


def sector_managers_audit_metadata(
    property_id: str,
    sector_id: str,
    change: SectorManagersChange,
    version: int,
    reason: str | None = None,
    operation_id: str | None = None,
) -> dict[str, object]:
    """Metadados dos eventos `PropertySectorManagersReplaced` e `PropertySectorManagersEnded`
    (research D10): so identificadores, nunca nome, e-mail, telefone ou CPF."""

    metadata: dict[str, object] = {
        "propertyId": property_id,
        "sectorId": sector_id,
        "addedUserIds": list(change.added_user_ids),
        "removedUserIds": list(change.removed_user_ids),
        "previousPrimaryUserId": change.previous_primary_id,
        "newPrimaryUserId": change.new_primary_id,
        "version": version,
    }
    if reason is not None:
        metadata["reason"] = reason
    if operation_id is not None:
        metadata["operationId"] = operation_id

    return metadata
