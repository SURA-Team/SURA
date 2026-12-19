"""Historico funcional da Estrutura Organizacional (ADR-029, ADR-035 e ADR-058; SPEC-012).

Tipos do item e funcoes puras que o montam a partir do estado anterior e do novo. Aqui nao
ha banco nem HTTP: quem chama entrega o autor, o instante, os nomes ja obtidos e o gerador
de identificadores em `HistoryContext`.

Ha um item por registro e por acao (research D5), so com os campos da lista fechada de D5 e
D6. O que nao mudou nao entra, e a alteracao que nao muda nada nao gera item: as funcoes
devolvem uma tupla vazia.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any, Protocol

from org_api.domain.job_title import JobTitle
from org_api.domain.property import Property, PropertyData, PropertyType
from org_api.domain.scope import HistoryTarget
from org_api.domain.sector import Sector

MANAGERS_FIELD = "managers"
SECTORS_FIELD = "sectors"
JOB_TITLES_FIELD = "jobTitles"
PROPERTY_TYPES_FIELD = "propertyTypes"
PARENT_JOB_TITLE_FIELD = "parentJobTitleId"


class HistoryAction(str, Enum):
    """Acoes do historico (`HistoryAction` do contrato)."""

    CREATED = "created"
    UPDATED = "updated"
    INACTIVATED = "inactivated"
    ACTIVATED = "activated"
    MANAGERS_CHANGED = "managersChanged"
    LINKS_CHANGED = "linksChanged"


class HistoryOrigin(str, Enum):
    """Operacao que causou um efeito automatico (`HistoryOrigin` do contrato; D4).

    Os quatro primeiros valores sao os motivos do evento `PropertySectorManagersEnded`.
    """

    USER_TRANSFERRED = "userTransferred"
    USER_INACTIVATED = "userInactivated"
    PROPERTY_INACTIVATED = "propertyInactivated"
    SECTOR_REMOVED_FROM_TYPE = "sectorRemovedFromType"
    PROPERTY_TYPE_SECTORS_CHANGED = "propertyTypeSectorsChanged"
    SECTOR_INACTIVATED = "sectorInactivated"
    PARENT_JOB_TITLE_INACTIVATED = "parentJobTitleInactivated"
    PARENT_JOB_TITLE_DELETED = "parentJobTitleDeleted"


@dataclass(frozen=True, slots=True)
class HistoryActor:
    """Quem fez a alteracao; `name` e nulo quando nao foi possivel obter o nome (FR-014)."""

    id: str
    name: str | None


@dataclass(frozen=True, slots=True)
class HistoryReference:
    """Registro citado por um campo, com o nome que tinha no momento da alteracao."""

    id: str
    name: str | None

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "name": self.name}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> HistoryReference:
        return cls(id=data["id"], name=data["name"])


@dataclass(frozen=True, slots=True)
class PrimaryManagers:
    """Quem era o responsavel principal antes e depois; `None` quando a lista nao tinha
    principal, como a do setor depois de um encerramento automatico (RN-ORG-47; D17)."""

    previous: str | None
    new: str | None


@dataclass(frozen=True, slots=True)
class FieldChange:
    """Campo alterado, com o valor anterior e o novo (`HistoryChange` do contrato).

    As referencias sao nulas nos campos que nao citam outro registro; nos que citam, seguem
    a ordem dos valores e ficam vazias quando nao ha nenhuma (D7). `primary` so existe no
    campo `managers` e diz quem era o principal, porque o primeiro da lista nem sempre e
    (D17).
    """

    field: str
    previous_value: Any
    new_value: Any
    previous_references: tuple[HistoryReference, ...] | None = None
    new_references: tuple[HistoryReference, ...] | None = None
    primary: PrimaryManagers | None = None

    def to_dict(self) -> dict[str, Any]:
        """Formato do contrato, que e tambem o gravado na coluna `changes`."""

        data: dict[str, Any] = {
            "field": self.field,
            "previousValue": self.previous_value,
            "newValue": self.new_value,
        }
        if self.previous_references is not None:
            data["previousReferences"] = [item.to_dict() for item in self.previous_references]
        if self.new_references is not None:
            data["newReferences"] = [item.to_dict() for item in self.new_references]
        if self.primary is not None:
            data["previousPrimaryId"] = self.primary.previous
            data["newPrimaryId"] = self.primary.new

        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> FieldChange:
        return cls(
            field=data["field"],
            previous_value=data["previousValue"],
            new_value=data["newValue"],
            previous_references=_references_from(data.get("previousReferences")),
            new_references=_references_from(data.get("newReferences")),
            primary=_primary_from(data),
        )


@dataclass(frozen=True, slots=True)
class HistoryEntry:
    """Item pronto para gravar, com o registro afetado.

    `target` diz de quem e o item, e so as chaves daquele registro sao preenchidas: a
    propriedade, o setor, os dois (setor na propriedade) ou o cargo.
    """

    entry_id: str
    target: HistoryTarget
    action: HistoryAction
    occurred_at: datetime
    actor: HistoryActor
    changes: tuple[FieldChange, ...] = ()
    origin: HistoryOrigin | None = None
    # Motivo digitado (RN-ORG-149); nenhuma operacao o recebe hoje.
    reason: str | None = None
    property_id: str | None = None
    sector_id: str | None = None
    job_title_id: str | None = None


@dataclass(frozen=True, slots=True)
class HistoryFilter:
    """Filtro da consulta (DOC-064, q1): periodo, com os dois limites incluidos, e acoes;
    sem acao, todas."""

    occurred_from: datetime | None = None
    occurred_to: datetime | None = None
    actions: tuple[HistoryAction, ...] = ()


@dataclass(frozen=True, slots=True)
class HistoryContext:
    """O que os itens de uma mesma operacao tem em comum.

    `occurred_at` e o instante gravado na alteracao. `user_names` traz os nomes obtidos
    antes da transacao; quem nao esta nele fica com o nome nulo (D3).
    """

    actor: HistoryActor
    occurred_at: datetime
    new_entry_id: Callable[[], str]
    user_names: Mapping[str, str | None]

    def user(self, user_id: str) -> HistoryReference:
        return HistoryReference(user_id, self.user_names.get(user_id))


class ManagerRole(Protocol):
    """Responsavel e papel: vale para a lista da propriedade e para a do setor."""

    @property
    def user_id(self) -> str: ...

    @property
    def primary(self) -> bool: ...


class EndedManagers(Protocol):
    """Lista do setor na propriedade alterada por um efeito automatico."""

    @property
    def property_id(self) -> str: ...

    @property
    def sector_id(self) -> str: ...

    @property
    def previous(self) -> Sequence[ManagerRole]: ...

    @property
    def remaining(self) -> Sequence[ManagerRole]: ...


# --- Propriedade -------------------------------------------------------------------------

# Campos comparados na edicao (D5). Nome normalizado, versao, datas, tipo e situacao nao
# entram: a situacao tem acao propria, e o tipo nao muda.
_PROPERTY_FIELDS: tuple[tuple[str, Callable[[PropertyData], Any]], ...] = (
    ("name", lambda data: data.name),
    ("document", lambda data: data.document),
    ("zipCode", lambda data: data.zip_code),
    ("stateCode", lambda data: data.state_code),
    ("city", lambda data: data.city),
    ("addressLine", lambda data: data.address_line),
    ("phone", lambda data: data.phone),
    ("email", lambda data: data.email),
    ("notes", lambda data: data.notes),
    ("photoFileId", lambda data: data.photo_file_id),
    ("photoDescription", lambda data: data.photo_description),
)


def property_entries(
    context: HistoryContext, previous: Property | None, current: Property
) -> tuple[HistoryEntry, ...]:
    """Itens da propriedade no cadastro, na edicao, na inativacao e na reativacao (D5).

    `previous` e o estado da linha travada, ou None no cadastro. Os responsaveis tem item
    proprio; na inativacao, ele leva a origem `propertyInactivated`.
    """

    property_id = current.property_id
    if previous is None:
        return (_property_entry(context, property_id, HistoryAction.CREATED),)

    entries: list[HistoryEntry] = []
    inactivated = not previous.is_inactive and current.is_inactive
    if previous.is_inactive != current.is_inactive:
        entries.append(_property_entry(context, property_id, _status_action(not inactivated)))
    changes = _field_changes(_PROPERTY_FIELDS, previous.data, current.data)
    if changes:
        entries.append(_property_entry(context, property_id, HistoryAction.UPDATED, changes))

    return (
        *entries,
        *property_managers_entries(
            context,
            property_id,
            previous.data.managers,
            current.data.managers,
            HistoryOrigin.PROPERTY_INACTIVATED if inactivated else None,
        ),
    )


def property_managers_entries(
    context: HistoryContext,
    property_id: str,
    previous: Iterable[ManagerRole],
    current: Iterable[ManagerRole],
    origin: HistoryOrigin | None = None,
) -> tuple[HistoryEntry, ...]:
    """`managersChanged` da propriedade (FR-016); sem mudanca na lista, nenhum item."""

    changes = _manager_changes(context, previous, current)
    if not changes:
        return ()

    return (
        _property_entry(context, property_id, HistoryAction.MANAGERS_CHANGED, changes, origin),
    )


# --- Setor e setor na propriedade --------------------------------------------------------

_SECTOR_FIELDS: tuple[tuple[str, Callable[[Sector], Any]], ...] = (
    ("name", lambda sector: sector.name),
    ("type", lambda sector: sector.type.value),
)


def sector_entries(
    context: HistoryContext, previous: Sector | None, current: Sector
) -> tuple[HistoryEntry, ...]:
    """Itens do setor no cadastro, na edicao, na inativacao e na reativacao (D5)."""

    return tuple(
        _sector_entry(context, current.sector_id, action, changes)
        for action, changes in _record_changes(_SECTOR_FIELDS, previous, current)
    )


def sector_managers_entries(
    context: HistoryContext,
    property_id: str,
    sector_id: str,
    previous: Iterable[ManagerRole],
    current: Iterable[ManagerRole],
    origin: HistoryOrigin | None = None,
) -> tuple[HistoryEntry, ...]:
    """`managersChanged` do setor na propriedade, na troca e nos encerramentos automaticos
    (FR-016); sem mudanca na lista, nenhum item."""

    changes = _manager_changes(context, previous, current)
    if not changes:
        return ()

    return (
        _entry(
            context,
            HistoryTarget.PROPERTY_SECTOR,
            HistoryAction.MANAGERS_CHANGED,
            changes,
            origin,
            property_id=property_id,
            sector_id=sector_id,
        ),
    )


def ended_sector_managers_entries(
    context: HistoryContext, ended: Iterable[EndedManagers], origin: HistoryOrigin
) -> tuple[HistoryEntry, ...]:
    """`managersChanged` de cada lista do setor encerrada ou reduzida por outra operacao."""

    return tuple(
        entry
        for item in ended
        for entry in sector_managers_entries(
            context, item.property_id, item.sector_id, item.previous, item.remaining, origin
        )
    )


# --- Cargo -------------------------------------------------------------------------------

_JOB_TITLE_FIELDS: tuple[tuple[str, Callable[[JobTitle], Any]], ...] = (
    ("name", lambda job_title: job_title.data.name),
    ("description", lambda job_title: job_title.data.description),
)


def job_title_entries(
    context: HistoryContext, previous: JobTitle | None, current: JobTitle
) -> tuple[HistoryEntry, ...]:
    """Itens do cargo no cadastro, na edicao, na inativacao e na reativacao (D5).

    O cargo superior tem funcao propria, e a exclusao nao gera item do proprio cargo.
    """

    return tuple(
        _job_title_entry(context, current.job_title_id, action, changes)
        for action, changes in _record_changes(_JOB_TITLE_FIELDS, previous, current)
    )


def job_title_parent_entries(
    context: HistoryContext,
    job_title_id: str,
    previous: HistoryReference | None,
    current: HistoryReference | None,
    origin: HistoryOrigin | None = None,
) -> tuple[HistoryEntry, ...]:
    """`linksChanged` da troca do cargo superior; None e o topo da arvore (D6)."""

    previous_id = previous.id if previous is not None else None
    current_id = current.id if current is not None else None
    if previous_id == current_id:
        return ()

    change = FieldChange(
        PARENT_JOB_TITLE_FIELD,
        previous_id,
        current_id,
        (previous,) if previous is not None else (),
        (current,) if current is not None else (),
    )

    return (
        _job_title_entry(context, job_title_id, HistoryAction.LINKS_CHANGED, (change,), origin),
    )


def job_title_inactivation_entries(
    context: HistoryContext,
    previous: JobTitle,
    current: JobTitle,
    relinked_ids: Sequence[str],
    removed: HistoryReference,
    parent: HistoryReference | None,
) -> tuple[HistoryEntry, ...]:
    """Itens da inativacao do cargo e de cada cargo religado por ela (SPEC-010, FR-025)."""

    origin = HistoryOrigin.PARENT_JOB_TITLE_INACTIVATED

    return (
        *job_title_entries(context, previous, current),
        *_relink_entries(context, relinked_ids, removed, parent, origin),
    )


def job_title_deletion_entries(
    context: HistoryContext,
    relinked_ids: Sequence[str],
    removed: HistoryReference,
    parent: HistoryReference | None,
) -> tuple[HistoryEntry, ...]:
    """Itens dos cargos religados pela exclusao do superior, que nao tem item proprio."""

    origin = HistoryOrigin.PARENT_JOB_TITLE_DELETED

    return _relink_entries(context, relinked_ids, removed, parent, origin)


def _relink_entries(
    context: HistoryContext,
    relinked_ids: Sequence[str],
    removed: HistoryReference,
    parent: HistoryReference | None,
    origin: HistoryOrigin,
) -> tuple[HistoryEntry, ...]:
    """O item de cargo superior em cada cargo que passou do removido ao superior dele."""

    return tuple(
        entry
        for job_title_id in relinked_ids
        for entry in job_title_parent_entries(context, job_title_id, removed, parent, origin)
    )


# --- Vinculos ----------------------------------------------------------------------------


def property_type_sectors_entries(
    context: HistoryContext,
    property_type: PropertyType,
    property_ids: Iterable[str],
    previous: Sequence[HistoryReference],
    current: Sequence[HistoryReference],
    previous_types: Mapping[str, Iterable[PropertyType]],
) -> tuple[HistoryEntry, ...]:
    """`linksChanged` da mudanca dos setores de um tipo de propriedade (D6).

    Um item em cada propriedade do tipo (`sectors`, com a origem) e um em cada setor
    incluido ou retirado (`propertyTypes`, sem origem). `property_ids` sao todas as
    propriedades do tipo, ativas e inativas, e `previous_types`, os tipos que cada setor
    incluido ou retirado tinha antes.
    """

    changes = _link_changes(SECTORS_FIELD, previous, current)
    if not changes:
        return ()

    entries = [
        _property_entry(
            context,
            property_id,
            HistoryAction.LINKS_CHANGED,
            changes,
            HistoryOrigin.PROPERTY_TYPE_SECTORS_CHANGED,
        )
        for property_id in property_ids
    ]
    current_ids = {item.id for item in current}
    for sector in _changed_references(previous, current):
        before = set(previous_types.get(sector.id, ()))
        after = before | {property_type} if sector.id in current_ids else before - {property_type}
        entries.append(
            _sector_entry(
                context,
                sector.id,
                HistoryAction.LINKS_CHANGED,
                (FieldChange(PROPERTY_TYPES_FIELD, _type_codes(before), _type_codes(after)),),
            )
        )

    return tuple(entries)


def sector_job_titles_entries(
    context: HistoryContext,
    sector: HistoryReference,
    previous: Sequence[HistoryReference],
    current: Sequence[HistoryReference],
    previous_sectors: Mapping[str, Sequence[HistoryReference]],
    origin: HistoryOrigin | None = None,
) -> tuple[HistoryEntry, ...]:
    """`linksChanged` da mudanca da lista de cargos de um setor (D6).

    Um item no setor (`jobTitles`) e um em cada cargo incluido ou retirado (`sectors`).
    `previous_sectors` sao os setores em que cada um desses cargos estava antes.
    """

    changes = _link_changes(JOB_TITLES_FIELD, previous, current)
    if not changes:
        return ()

    entries = [
        _sector_entry(context, sector.id, HistoryAction.LINKS_CHANGED, changes, origin)
    ]
    current_ids = {item.id for item in current}
    for job_title in _changed_references(previous, current):
        before = tuple(previous_sectors.get(job_title.id, ()))
        others = tuple(item for item in before if item.id != sector.id)
        after = (*others, sector) if job_title.id in current_ids else others
        entries.append(
            _job_title_entry(
                context,
                job_title.id,
                HistoryAction.LINKS_CHANGED,
                _link_changes(SECTORS_FIELD, before, after),
                origin,
            )
        )

    return tuple(entries)


def sector_inactivation_entries(
    context: HistoryContext,
    previous: Sector,
    current: Sector,
    job_titles: Sequence[HistoryReference],
    previous_sectors: Mapping[str, Sequence[HistoryReference]],
) -> tuple[HistoryEntry, ...]:
    """Itens da inativacao do setor e da lista de cargos que ela retira (SPEC-010, FR-025)."""

    return (
        *sector_entries(context, previous, current),
        *sector_job_titles_entries(
            context,
            HistoryReference(current.sector_id, current.name),
            job_titles,
            (),
            previous_sectors,
            HistoryOrigin.SECTOR_INACTIVATED,
        ),
    )


# --- Apoio -------------------------------------------------------------------------------


class _WithStatus(Protocol):
    @property
    def is_active(self) -> bool: ...


def _record_changes[RecordT: _WithStatus](
    fields: Iterable[tuple[str, Callable[[RecordT], Any]]],
    previous: RecordT | None,
    current: RecordT,
) -> Iterable[tuple[HistoryAction, tuple[FieldChange, ...]]]:
    """Acoes do setor ou do cargo entre o estado anterior e o novo, uma por item."""

    if previous is None:
        yield HistoryAction.CREATED, ()
        return

    if previous.is_active != current.is_active:
        yield _status_action(current.is_active), ()
    changes = _field_changes(fields, previous, current)
    if changes:
        yield HistoryAction.UPDATED, changes


def _status_action(active: bool) -> HistoryAction:
    return HistoryAction.ACTIVATED if active else HistoryAction.INACTIVATED


def _field_changes[DataT](
    fields: Iterable[tuple[str, Callable[[DataT], Any]]], previous: DataT, current: DataT
) -> tuple[FieldChange, ...]:
    return tuple(
        FieldChange(field, value_of(previous), value_of(current))
        for field, value_of in fields
        if value_of(previous) != value_of(current)
    )


def _manager_changes(
    context: HistoryContext, previous: Iterable[ManagerRole], current: Iterable[ManagerRole]
) -> tuple[FieldChange, ...]:
    """Lista completa antes e depois, com o principal primeiro e os demais pela ordem do
    identificador, para que so a ordem nao pareca uma mudanca (D7).

    A comparacao considera o papel: a lista do setor pode estar sem principal (RN-ORG-47),
    e definir o principal e uma troca mesmo quando a ordem dos identificadores nao muda.
    """

    before, after = _ordered(previous), _ordered(current)
    if before == after:
        return ()

    before_ids = [user_id for user_id, _ in before]
    after_ids = [user_id for user_id, _ in after]

    return (
        FieldChange(
            MANAGERS_FIELD,
            before_ids,
            after_ids,
            tuple(context.user(user_id) for user_id in before_ids),
            tuple(context.user(user_id) for user_id in after_ids),
            PrimaryManagers(_primary_of(before), _primary_of(after)),
        ),
    )


def _primary_of(managers: Sequence[tuple[str, bool]]) -> str | None:
    return next((user_id for user_id, primary in managers if primary), None)


def _ordered(managers: Iterable[ManagerRole]) -> list[tuple[str, bool]]:
    return sorted(
        ((manager.user_id, manager.primary) for manager in managers),
        key=lambda item: (not item[1], item[0]),
    )


def _link_changes(
    field: str, previous: Sequence[HistoryReference], current: Sequence[HistoryReference]
) -> tuple[FieldChange, ...]:
    """Lista completa antes e depois; a que so mudou de ordem tem os mesmos vinculos."""

    if not _changed_references(previous, current):
        return ()

    return (
        FieldChange(
            field,
            [item.id for item in previous],
            [item.id for item in current],
            tuple(previous),
            tuple(current),
        ),
    )


def _changed_references(
    previous: Sequence[HistoryReference], current: Sequence[HistoryReference]
) -> tuple[HistoryReference, ...]:
    """Referencias retiradas e incluidas, nesta ordem."""

    previous_ids = {item.id for item in previous}
    current_ids = {item.id for item in current}

    return (
        *(item for item in previous if item.id not in current_ids),
        *(item for item in current if item.id not in previous_ids),
    )


def _type_codes(types: Iterable[PropertyType]) -> list[str]:
    """Codigos na ordem do contrato, para a lista nao depender da ordem de leitura."""

    present = set(types)

    return [property_type.value for property_type in PropertyType if property_type in present]


def _property_entry(
    context: HistoryContext,
    property_id: str,
    action: HistoryAction,
    changes: tuple[FieldChange, ...] = (),
    origin: HistoryOrigin | None = None,
) -> HistoryEntry:
    return _entry(
        context, HistoryTarget.PROPERTY, action, changes, origin, property_id=property_id
    )


def _sector_entry(
    context: HistoryContext,
    sector_id: str,
    action: HistoryAction,
    changes: tuple[FieldChange, ...] = (),
    origin: HistoryOrigin | None = None,
) -> HistoryEntry:
    return _entry(context, HistoryTarget.SECTOR, action, changes, origin, sector_id=sector_id)


def _job_title_entry(
    context: HistoryContext,
    job_title_id: str,
    action: HistoryAction,
    changes: tuple[FieldChange, ...] = (),
    origin: HistoryOrigin | None = None,
) -> HistoryEntry:
    return _entry(
        context, HistoryTarget.JOB_TITLE, action, changes, origin, job_title_id=job_title_id
    )


def _entry(
    context: HistoryContext,
    target: HistoryTarget,
    action: HistoryAction,
    changes: tuple[FieldChange, ...],
    origin: HistoryOrigin | None,
    **keys: str,
) -> HistoryEntry:
    return HistoryEntry(
        entry_id=context.new_entry_id(),
        target=target,
        action=action,
        occurred_at=context.occurred_at,
        actor=context.actor,
        changes=changes,
        origin=origin,
        **keys,
    )


def _primary_from(data: Mapping[str, Any]) -> PrimaryManagers | None:
    """Item gravado antes do campo (D17) volta sem ele."""

    if "previousPrimaryId" not in data and "newPrimaryId" not in data:
        return None

    return PrimaryManagers(data.get("previousPrimaryId"), data.get("newPrimaryId"))


def _references_from(
    items: Iterable[Mapping[str, Any]] | None,
) -> tuple[HistoryReference, ...] | None:
    if items is None:
        return None

    return tuple(HistoryReference.from_dict(item) for item in items)
