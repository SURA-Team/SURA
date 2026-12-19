"""Equipe do gestor organizacional (SPEC-038, T008; D1, D3 e D9; ADR-061).

A equipe e derivada a cada pedido, sem tabela nem cache (ADR-061, item 2): Estrutura
Organizacional diz as unidades (propriedade, setor) de que a pessoa e gestor
(`getOrganizationalManagerUnits`), e o Servico de Usuarios diz quem esta ativo nelas, pelo vinculo
oficial vigente (`listUserDirectory` com `sectorId`, uma chamada por propriedade). O principal
de um setor responde ao principal da propriedade (DEC-093): a unidade dele traz so ele, que e
conferido por `lookupUserDirectory`. O proprio gestor fica fora (FR-002). Quem sai da unidade,
por transferencia, inativacao ou troca do responsavel principal, sai da equipe no pedido
seguinte (FR-009).

Qualquer dependencia fora do ar devolve HTTP 503 (*fail closed*): sem saber a equipe, nada e
mostrado.
"""

from __future__ import annotations

import time as clock
import unicodedata
from dataclasses import dataclass, field

from tasks_api.application.errors import InvalidFieldError, TeamNotManagerError
from tasks_api.application.ports.managed_units import ManagedUnitRef, ManagedUnits
from tasks_api.application.ports.user_directory import (
    LOOKUP_MAX_IDS,
    DirectoryEntry,
    UserDirectory,
)

# Limite de pessoas do painel, sem paginacao (D9).
MAX_TEAM_MEMBERS = 200
REASON_NOT_MANAGED = "not_managed"


@dataclass(frozen=True, slots=True)
class TeamMemberRef:
    """Pessoa da equipe, com o que o painel mostra e se o gestor pode atribuir a ela."""

    entry: DirectoryEntry
    can_assign: bool
    # Nome da propriedade do vinculo, para o gestor de mais de uma (TAR 38.08 e 38.16).
    property_name: str


@dataclass(frozen=True, slots=True)
class Team:
    """A equipe de um gestor: todas as unidades dele, para o filtro, e todas as pessoas das
    unidades pedidas, pelo nome. O corte de `MAX_TEAM_MEMBERS` e so da lista do painel: os
    indicadores contam a equipe inteira."""

    units: tuple[ManagedUnitRef, ...]
    members: tuple[TeamMemberRef, ...]
    # Milissegundos em cada dependencia, para o log do painel (D12).
    latencies_ms: dict[str, int] = field(default_factory=dict)


def _fold(name: str | None) -> str:
    decomposed = unicodedata.normalize("NFKD", name or "")
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


class TeamScope:
    def __init__(self, managed_units: ManagedUnits, users: UserDirectory) -> None:
        self._units = managed_units
        self._users = users

    def units_of(self, manager_id: str, correlation_id: str | None) -> tuple[ManagedUnitRef, ...]:
        return self._units.units_of(manager_id, correlation_id)

    def team(
        self,
        manager_id: str,
        correlation_id: str | None,
        *,
        property_id: str | None = None,
        sector_id: str | None = None,
    ) -> Team:
        """A equipe, com o filtro opcional por unidade (FR-008).

        Quem nao e gestor de nada: `TeamNotManagerError`. Uma unidade que nao e dele:
        `InvalidFieldError` (HTTP 400).
        """

        started = clock.perf_counter()
        units = self._units.units_of(manager_id, correlation_id)
        org_ms = _elapsed_ms(started)
        if not units:
            raise TeamNotManagerError
        chosen = _filter_units(units, property_id, sector_id)

        started = clock.perf_counter()

        by_property: dict[str, list[str]] = {}
        for unit in chosen:
            if unit.only_user_id is None:
                by_property.setdefault(unit.property_id, []).append(unit.sector_id)
        entries: dict[str, DirectoryEntry] = {}
        for prop_id, sector_ids in by_property.items():
            for entry in self._users.list_in_sectors(prop_id, sector_ids, correlation_id):
                if entry.active and entry.id != manager_id and _covered(chosen, entry):
                    entries[entry.id] = entry

        # O gestor, para `canAssign` (FR-007, D9), e os principais de setor (DEC-093).
        primaries = {unit.only_user_id for unit in chosen if unit.only_user_id is not None}
        people = self._lookup([manager_id, *sorted(primaries - {manager_id})], correlation_id)
        manager = people.pop(manager_id, None)
        for entry in people.values():
            if entry.active and _covered(chosen, entry):
                entries[entry.id] = entry
        manager_property = (
            manager.property_id if manager is not None and manager.active else None
        )
        users_ms = _elapsed_ms(started)
        members = sorted(entries.values(), key=lambda entry: (_fold(entry.name), entry.id))
        # Toda pessoa da equipe esta numa das unidades pedidas, que trazem o nome.
        property_names = {unit.property_id: unit.property_name for unit in chosen}
        return Team(
            latencies_ms={"org-api": org_ms, "users-api": users_ms},
            units=units,
            members=tuple(
                TeamMemberRef(
                    entry=entry,
                    can_assign=manager_property is not None
                    and entry.property_id == manager_property,
                    property_name=property_names[entry.property_id or ""],
                )
                for entry in members
            ),
        )

    def manages(self, manager_id: str, user_id: str, correlation_id: str | None) -> bool:
        """Se `user_id` e da equipe do gestor agora: ativo, numa das unidades dele e outra
        pessoa. Quem nao e gestor de nada: `TeamNotManagerError`."""

        units = self._units.units_of(manager_id, correlation_id)
        if not units:
            raise TeamNotManagerError
        return self._in_units(units, manager_id, user_id, correlation_id)

    def reads(self, manager_id: str, assignee_id: str, correlation_id: str | None) -> bool:
        """Se o gestor le a tarefa atribuida a `assignee_id` (terceira via de `getTask`,
        SPEC-038, D5). Quem nao e gestor de nada nao le: `False`, sem erro."""

        units = self._units.units_of(manager_id, correlation_id)
        return bool(units) and self._in_units(units, manager_id, assignee_id, correlation_id)

    def _in_units(
        self,
        units: tuple[ManagedUnitRef, ...],
        manager_id: str,
        user_id: str,
        correlation_id: str | None,
    ) -> bool:
        if user_id == manager_id:
            return False
        entry = next(
            (item for item in self._users.lookup([user_id], correlation_id) if item.id == user_id),
            None,
        )
        return entry is not None and entry.active and _covered(units, entry)

    def _lookup(self, ids: list[str], correlation_id: str | None) -> dict[str, DirectoryEntry]:
        found: dict[str, DirectoryEntry] = {}
        for start in range(0, len(ids), LOOKUP_MAX_IDS):
            chunk = ids[start : start + LOOKUP_MAX_IDS]
            for entry in self._users.lookup(chunk, correlation_id):
                found[entry.id] = entry
        return found


def _covered(units: tuple[ManagedUnitRef, ...], entry: DirectoryEntry) -> bool:
    return any(unit.covers(entry.id, entry.property_id, entry.sector_id) for unit in units)


def _elapsed_ms(started: float) -> int:
    return round((clock.perf_counter() - started) * 1000)


def _filter_units(
    units: tuple[ManagedUnitRef, ...], property_id: str | None, sector_id: str | None
) -> tuple[ManagedUnitRef, ...]:
    if property_id is None and sector_id is None:
        return units
    if property_id is None:
        raise InvalidFieldError("propertyId", "required")
    chosen = tuple(
        unit
        for unit in units
        if unit.property_id == property_id and (sector_id is None or unit.sector_id == sector_id)
    )
    if not chosen:
        raise InvalidFieldError("sectorId" if sector_id is not None else "propertyId", "invalid_format")
    return chosen
