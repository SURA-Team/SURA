"""Responsaveis de propriedade na transferencia e na inativacao de usuario (SPEC-013, ADR-040).

Os responsaveis sao dado de Estrutura Organizacional (ADR-001). O Servico de Usuarios so
orquestra: pede o calculo do efeito (`checkUserPropertyManagerChange`), aplica-o
(`applyUserPropertyManagerChange`) e repassa os bloqueios (pesquisa D5, D6 e D9).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

# Aviso de `TransferEnvelope.warnings`: o destino ja tem 5 responsaveis (FR-012).
PROPERTY_MANAGERS_LIMIT_REACHED = "PROPERTY_MANAGERS_LIMIT_REACHED"


class ManagerChangeKind(StrEnum):
    """`kind` de `UserPropertyManagerChangeInput`."""

    TRANSFER = "transfer"
    INACTIVATION = "inactivation"


@dataclass(frozen=True, slots=True)
class PrimaryManagerChoice:
    """Novo principal de uma propriedade, entre os que ficam (`PrimaryManagerReplacement`,
    FR-013 e `RN-ORG-38`)."""

    property_id: str
    user_id: str


@dataclass(frozen=True, slots=True)
class PropertyManagerChange:
    """`UserPropertyManagerChangeInput`: a mudanca de vinculo que pode afetar responsaveis.

    `origin_property_id` e `destination_property_id` so na transferencia. `primary_managers`
    nulo fica fora do corpo; a lista recebida, mesmo vazia, vai como veio.
    `requested_by` e quem pede a operacao, autor no historico da propriedade (pesquisa D8).
    `destination_sector_id`, so na transferencia, e o setor de destino: o usuario continua
    na lista de responsaveis desse setor na propriedade de destino, se ja estiver nela
    (SPEC-009, pesquisa D3).
    """

    user_id: str
    kind: ManagerChangeKind
    requested_by: str
    origin_property_id: str | None = None
    destination_property_id: str | None = None
    primary_managers: tuple[PrimaryManagerChoice, ...] | None = None
    destination_sector_id: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyManagerEffect:
    """Uma linha de `effects`: `ended` encerra a responsabilidade e `added` acrescenta o
    usuario como adicional."""

    property_id: str
    property_name: str
    change: str
    new_primary_user_id: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyManagerWarning:
    """Aviso que nao impede a operacao (`PROPERTY_MANAGERS_LIMIT_REACHED`, FR-012)."""

    code: str
    property_id: str
    property_name: str | None = None


@dataclass(frozen=True, slots=True)
class PropertyManagerChangeResult:
    """`UserPropertyManagerChangeResult`: o efeito calculado ou aplicado."""

    effects: tuple[PropertyManagerEffect, ...] = ()
    warnings: tuple[PropertyManagerWarning, ...] = ()


@dataclass(frozen=True, slots=True)
class RemainingManager:
    """Responsavel que fica na propriedade; o nome vem da base do Servico de Usuarios
    (pesquisa D9) e fica nulo para quem nao tem nome. `job_title_name` e
    `link_property_name` sao o cargo e a propriedade do vinculo oficial, com os nomes de
    Estrutura Organizacional, nulos quando nao ha vinculo ou a consulta falha (research D10)."""

    user_id: str
    name: str | None = None
    job_title_name: str | None = None
    link_property_name: str | None = None


@dataclass(frozen=True, slots=True)
class LastManagerProperty:
    """Propriedade que ficaria sem responsavel (`details.properties` do 409
    `USER_IS_LAST_PROPERTY_MANAGER`; research D11)."""

    property_id: str
    property_name: str


@dataclass(frozen=True, slots=True)
class PrimaryManagerBlock:
    """Propriedade em que o usuario e o principal e ha outros responsaveis (`RN-ORG-38`)."""

    property_id: str
    property_name: str
    remaining_managers: tuple[RemainingManager, ...]
