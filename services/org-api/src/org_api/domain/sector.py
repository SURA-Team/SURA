"""Entidade Setor do dominio de Estrutura Organizacional."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from org_api.domain.sector_name import normalize_sector_name


class SectorType(str, Enum):
    """Tipos de setor do contrato (`SectorType`)."""

    OPERATIONAL = "operational"
    ADMINISTRATIVE = "administrative"
    SUPPORT = "support"


class SectorStatus(str, Enum):
    """Situacoes do setor no contrato (`Sector.status`)."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class SectorPresence(str, Enum):
    """Valores da presenca do setor (`SectorPresence`), derivada dos tipos das
    propriedades vinculadas (ADR-017)."""

    HOTELS = "hotels"
    HEADQUARTERS = "headquarters"


@dataclass(frozen=True, slots=True)
class Sector:
    """Setor global da Rede Andrade, como Recepcao ou Governanca.

    A presenca e somente leitura: ela e mantida pelo vinculo atomico de setores a
    propriedade (`PUT /properties/{id}/sectors`, ADR-017 e TASK-ORG-002). Nao existe
    exclusao de setor em producao (`RN-ORG-72`).
    """

    sector_id: str
    name: str
    type: SectorType
    status: SectorStatus
    presence: tuple[SectorPresence, ...]
    created_at: datetime
    updated_at: datetime

    @classmethod
    def new(
        cls,
        sector_id: str,
        name: str,
        sector_type: SectorType,
        created_at: datetime,
    ) -> Sector:
        """Cria um setor novo: ativo e sem presenca em propriedades (FEAT-ORG-003)."""

        return cls(
            sector_id=sector_id,
            name=name,
            type=sector_type,
            status=SectorStatus.ACTIVE,
            presence=(),
            created_at=created_at,
            updated_at=created_at,
        )

    @property
    def normalized_name(self) -> str:
        """Forma do nome usada na unicidade, sem caixa e sem acento (`RN-ORG-67`)."""

        return normalize_sector_name(self.name)

    @property
    def is_active(self) -> bool:
        return self.status is SectorStatus.ACTIVE
