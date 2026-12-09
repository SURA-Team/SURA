"""Efeito da transferencia e da inativacao de usuario sobre os responsaveis da propriedade
(SPEC-013, ADR-040; research D6).

| Operacao | Propriedades afetadas | Efeito |
|---|---|---|
| Inativacao | Todas em que o usuario e responsavel (`RN-ORG-111`) | `ended` em cada uma |
| Transferencia para outra propriedade | So a origem, se ele responde por ela (FR-014) | `ended` na origem e `added` no destino, como adicional (FR-012) |
| Transferencia na mesma propriedade | Nenhuma | Nenhum |

Ordem das recusas: o formato da entrada (400); o unico responsavel (409
`USER_IS_LAST_PROPERTY_MANAGER`), que nao se resolve no mesmo fluxo; `primaryManagers`
invalido (400); e o principal sem substituto (409 `USER_IS_PRIMARY_PROPERTY_MANAGER`). O
servidor nunca promove um adicional por conta propria (`RN-ORG-38`).

A SPEC-009 acrescenta a saida do usuario das listas de responsaveis de setor
(`sector_effects`, research D3), calculada em `property_sector_managers.py`. Ela nunca
bloqueia a operacao.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum
from typing import Any

from org_api.domain.property import Property
from org_api.domain.property_managers import (
    MAX_PROPERTY_MANAGERS,
    PropertyManagerAssignment,
    order_managers,
)

CHANGE_ENDED = "ended"
CHANGE_ADDED = "added"
PROPERTY_MANAGERS_LIMIT_REACHED = "PROPERTY_MANAGERS_LIMIT_REACHED"
PRIMARY_MANAGERS_FIELD = "primaryManagers"


class UserManagerChangeKind(str, Enum):
    """Operacao do Servico de Usuarios que afeta os responsaveis."""

    TRANSFER = "transfer"
    INACTIVATION = "inactivation"


@dataclass(frozen=True, slots=True)
class PrimaryManagerReplacement:
    """Novo principal de uma propriedade, escolhido entre os que ficam (FR-013)."""

    property_id: str
    user_id: str


@dataclass(frozen=True, slots=True)
class UserManagerChange:
    """Entrada de `checkUserPropertyManagerChange` e `applyUserPropertyManagerChange`."""

    user_id: str
    kind: UserManagerChangeKind
    requested_by: str
    origin_property_id: str | None = None
    destination_property_id: str | None = None
    primary_managers: tuple[PrimaryManagerReplacement, ...] = ()
    # Setor de destino da transferencia: o usuario continua na lista desse par, se ja
    # estiver nela (SPEC-009, research D3).
    destination_sector_id: str | None = None

    def request_hash(self) -> str:
        """Resumo da operacao para a idempotencia: a mesma chave com outra operacao e conflito.

        Identifica so a operacao: o usuario, o tipo, a origem e o destino, com o setor de
        destino quando informado (DEC-058, q3). `requestedBy` e
        `primaryManagers` ficam de fora, porque dizem quem pediu e o que foi escolhido da
        primeira vez: a retomada de uma inativacao pendente por outra pessoa, ou sem repetir
        a escolha, e a mesma operacao e devolve o resultado gravado (research D5).
        """

        canonical = {
            "userId": self.user_id,
            "kind": self.kind.value,
            "originPropertyId": self.origin_property_id,
            "destinationPropertyId": self.destination_property_id,
        }
        # So entra quando informado, para o resumo das operacoes ja gravadas sem o setor
        # continuar o mesmo (DEC-058, q3).
        if self.destination_sector_id is not None:
            canonical["destinationSectorId"] = self.destination_sector_id
        encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")

        return hashlib.sha256(encoded).hexdigest()


@dataclass(frozen=True, slots=True)
class ManagerChangeEffect:
    """Uma linha de `effects`: a propriedade e o que muda nela para o usuario."""

    property_id: str
    property_name: str
    change: str
    new_primary_user_id: str | None = None


@dataclass(frozen=True, slots=True)
class SectorManagerChangeEffect:
    """Uma linha de `sectorEffects`: a lista do setor na propriedade de que o usuario sai
    (SPEC-009, research D3). `new_primary_user_id` e quem passa a principal."""

    property_id: str
    sector_id: str
    change: str
    new_primary_user_id: str | None = None


@dataclass(frozen=True, slots=True)
class ManagerChangeWarning:
    """Aviso que nao impede a operacao: o destino ja tem 5 responsaveis (FR-012)."""

    code: str
    property_id: str
    property_name: str


@dataclass(frozen=True, slots=True)
class UserManagerChangeResult:
    """Efeito calculado ou aplicado (`UserPropertyManagerChangeResult`)."""

    user_id: str
    kind: UserManagerChangeKind
    effects: tuple[ManagerChangeEffect, ...] = ()
    warnings: tuple[ManagerChangeWarning, ...] = ()
    sector_effects: tuple[SectorManagerChangeEffect, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Formato do contrato, gravado para devolver na repeticao da operacao."""

        return {
            "userId": self.user_id,
            "kind": self.kind.value,
            "effects": [
                {
                    "propertyId": effect.property_id,
                    "propertyName": effect.property_name,
                    "change": effect.change,
                    **(
                        {"newPrimaryUserId": effect.new_primary_user_id}
                        if effect.new_primary_user_id
                        else {}
                    ),
                }
                for effect in self.effects
            ],
            "warnings": [
                {
                    "code": warning.code,
                    "propertyId": warning.property_id,
                    "propertyName": warning.property_name,
                }
                for warning in self.warnings
            ],
            "sectorEffects": [
                {
                    "propertyId": effect.property_id,
                    "sectorId": effect.sector_id,
                    "change": effect.change,
                    **(
                        {"newPrimaryUserId": effect.new_primary_user_id}
                        if effect.new_primary_user_id
                        else {}
                    ),
                }
                for effect in self.sector_effects
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> UserManagerChangeResult:
        return cls(
            user_id=data["userId"],
            kind=UserManagerChangeKind(data["kind"]),
            effects=tuple(
                ManagerChangeEffect(
                    property_id=item["propertyId"],
                    property_name=item["propertyName"],
                    change=item["change"],
                    new_primary_user_id=item.get("newPrimaryUserId"),
                )
                for item in data["effects"]
            ),
            warnings=tuple(
                ManagerChangeWarning(
                    code=item["code"],
                    property_id=item["propertyId"],
                    property_name=item["propertyName"],
                )
                for item in data["warnings"]
            ),
            # Resultados gravados antes da SPEC-009 nao tem `sectorEffects`.
            sector_effects=tuple(
                SectorManagerChangeEffect(
                    property_id=item["propertyId"],
                    sector_id=item["sectorId"],
                    change=item["change"],
                    new_primary_user_id=item.get("newPrimaryUserId"),
                )
                for item in data.get("sectorEffects", [])
            ),
        )


@dataclass(frozen=True, slots=True)
class ComputedManagerChange:
    """Resultado do calculo e as propriedades que mudam, ainda nao gravadas."""

    result: UserManagerChangeResult
    previous: tuple[Property, ...]
    updated: tuple[Property, ...]


class UserManagerChangeInvalidError(Exception):
    """Entrada recusada (HTTP 400, `VALIDATION_ERROR`, com `details.field`)."""

    def __init__(self, field: str) -> None:
        super().__init__(field)
        self.field = field


@dataclass(frozen=True, slots=True)
class LastManagerProperty:
    """Propriedade em que o usuario e o unico responsavel (`details.properties`)."""

    property_id: str
    property_name: str


class UserIsLastPropertyManagerError(Exception):
    """O usuario e o unico responsavel de alguma propriedade afetada (HTTP 409,
    `USER_IS_LAST_PROPERTY_MANAGER`, com `details.propertyIds` e `details.properties`;
    `RN-ORG-39`, `RN-USER-85`; SPEC-013, research D11)."""

    def __init__(self, properties: tuple[LastManagerProperty, ...]) -> None:
        super().__init__(properties)
        self.properties = properties
        self.property_ids = tuple(item.property_id for item in properties)


@dataclass(frozen=True, slots=True)
class PrimaryManagerBlock:
    """Propriedade em que o usuario e o principal e falta o novo principal."""

    property_id: str
    property_name: str
    remaining_manager_ids: tuple[str, ...]


class UserIsPrimaryPropertyManagerError(Exception):
    """O usuario e o principal e falta o novo principal (HTTP 409,
    `USER_IS_PRIMARY_PROPERTY_MANAGER`, com `details.properties`; `RN-ORG-38`, FR-013)."""

    def __init__(self, properties: tuple[PrimaryManagerBlock, ...]) -> None:
        super().__init__(properties)
        self.properties = properties


def compute_user_manager_change(
    change: UserManagerChange,
    managed: Sequence[Property],
    destination: Property | None,
    now: datetime,
) -> ComputedManagerChange:
    """Calcula o efeito da operacao, sem gravar.

    `managed` sao as propriedades em que o usuario e responsavel; `destination` e a
    propriedade de destino da transferencia, ja lida (None na inativacao).
    """

    _validate_shape(change, destination)

    affected = _affected_properties(change, managed)
    last = tuple(
        LastManagerProperty(property_id=prop.property_id, property_name=prop.data.name)
        for prop in affected
        if len(prop.data.managers) == 1
    )
    if last:
        raise UserIsLastPropertyManagerError(last)

    replacements = _validated_replacements(change, affected)
    missing = tuple(
        PrimaryManagerBlock(
            property_id=prop.property_id,
            property_name=prop.data.name,
            remaining_manager_ids=tuple(
                manager.user_id
                for manager in prop.data.managers
                if manager.user_id != change.user_id
            ),
        )
        for prop in affected
        if _is_primary(prop, change.user_id) and prop.property_id not in replacements
    )
    if missing:
        raise UserIsPrimaryPropertyManagerError(missing)

    effects: list[ManagerChangeEffect] = []
    warnings: list[ManagerChangeWarning] = []
    previous: list[Property] = []
    updated: list[Property] = []

    for prop in affected:
        new_primary = replacements.get(prop.property_id)
        remaining = tuple(
            replace(manager, primary=manager.user_id == new_primary) if new_primary else manager
            for manager in prop.data.managers
            if manager.user_id != change.user_id
        )
        previous.append(prop)
        updated.append(
            prop.with_data(replace(prop.data, managers=order_managers(remaining)), updated_at=now)
        )
        effects.append(
            ManagerChangeEffect(prop.property_id, prop.data.name, CHANGE_ENDED, new_primary)
        )

    if affected and change.kind is UserManagerChangeKind.TRANSFER and destination is not None:
        _add_to_destination(change, destination, now, effects, warnings, previous, updated)

    return ComputedManagerChange(
        result=UserManagerChangeResult(
            user_id=change.user_id,
            kind=change.kind,
            effects=tuple(effects),
            warnings=tuple(warnings),
        ),
        previous=tuple(previous),
        updated=tuple(updated),
    )


def _validate_shape(change: UserManagerChange, destination: Property | None) -> None:
    """Origem e destino obrigatorios na transferencia e recusados na inativacao."""

    if change.kind is UserManagerChangeKind.TRANSFER:
        if not change.origin_property_id:
            raise UserManagerChangeInvalidError("originPropertyId")
        if not change.destination_property_id or destination is None:
            raise UserManagerChangeInvalidError("destinationPropertyId")
        return

    if change.origin_property_id is not None:
        raise UserManagerChangeInvalidError("originPropertyId")
    if change.destination_property_id is not None:
        raise UserManagerChangeInvalidError("destinationPropertyId")
    if change.destination_sector_id is not None:
        raise UserManagerChangeInvalidError("destinationSectorId")


def _affected_properties(
    change: UserManagerChange, managed: Sequence[Property]
) -> tuple[Property, ...]:
    """Inativacao: todas (`RN-ORG-111`); transferencia: so a origem, se mudar de
    propriedade (FR-014, `RN-ORG-50` e `RN-ORG-51`)."""

    if change.kind is UserManagerChangeKind.INACTIVATION:
        return tuple(managed)

    if change.origin_property_id == change.destination_property_id:
        return ()

    return tuple(prop for prop in managed if prop.property_id == change.origin_property_id)


def _validated_replacements(
    change: UserManagerChange, affected: Sequence[Property]
) -> dict[str, str]:
    """Confere `primaryManagers`: uma propriedade so uma vez, so onde o usuario e o
    principal encerrado e so com quem fica (FR-013)."""

    by_id = {prop.property_id: prop for prop in affected}
    replacements: dict[str, str] = {}

    for item in change.primary_managers:
        prop = by_id.get(item.property_id)
        if item.property_id in replacements or prop is None or not _is_primary(
            prop, change.user_id
        ):
            raise UserManagerChangeInvalidError(PRIMARY_MANAGERS_FIELD)
        staying = {m.user_id for m in prop.data.managers if m.user_id != change.user_id}
        if item.user_id not in staying:
            raise UserManagerChangeInvalidError(PRIMARY_MANAGERS_FIELD)
        replacements[item.property_id] = item.user_id

    return replacements


def _add_to_destination(
    change: UserManagerChange,
    destination: Property,
    now: datetime,
    effects: list[ManagerChangeEffect],
    warnings: list[ManagerChangeWarning],
    previous: list[Property],
    updated: list[Property],
) -> None:
    """O usuario passa a adicional do destino, se houver vaga (FR-012).

    Ja responsavel pelo destino, nada muda nele. Com 5 responsaveis, o aviso
    `PROPERTY_MANAGERS_LIMIT_REACHED` substitui o `added`. A propriedade inativa nao tem
    responsaveis (`RN-ORG-40`) e nao recebe nenhum. O Servico de Usuarios ja recusa a
    transferencia para propriedade inativa (400 em `propertyId`, na validacao do destino):
    este ramo so cobre o destino inativado entre aquela validacao e o `apply`.
    """

    managers = destination.data.managers
    if destination.is_inactive or any(m.user_id == change.user_id for m in managers):
        return

    if len(managers) >= MAX_PROPERTY_MANAGERS:
        warnings.append(
            ManagerChangeWarning(
                PROPERTY_MANAGERS_LIMIT_REACHED, destination.property_id, destination.data.name
            )
        )
        return

    # Num destino ativo sem responsaveis (dado anterior a regra), o unico responsavel e o
    # principal (`RN-ORG-35`).
    added = PropertyManagerAssignment(
        user_id=change.user_id, primary=not managers, started_at=now
    )
    previous.append(destination)
    updated.append(
        destination.with_data(
            replace(destination.data, managers=order_managers((*managers, added))),
            updated_at=now,
        )
    )
    effects.append(
        ManagerChangeEffect(destination.property_id, destination.data.name, CHANGE_ADDED)
    )


def _is_primary(prop: Property, user_id: str) -> bool:
    return any(m.user_id == user_id and m.primary for m in prop.data.managers)
