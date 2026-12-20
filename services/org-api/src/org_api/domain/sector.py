"""Entidade Setor do dominio de Estrutura Organizacional."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum

from org_api.domain.sector_name import normalize_sector_name

SECTOR_CODE_PREFIX = "SET"


def format_sector_code(number: int) -> str:
    """Monta o codigo interno a partir do numero da sequencia, como `SET-0001`.

    Acima de 9999 a numeracao continua com mais digitos, sem alterar os codigos
    anteriores (`RN-ORG-66`).
    """

    return f"{SECTOR_CODE_PREFIX}-{number:04d}"


class SectorType(str, Enum):
    """Tipos de setor do contrato (`SectorType`)."""

    OPERATIONAL = "operational"
    ADMINISTRATIVE = "administrative"
    SUPPORT = "support"


# Rotulos do cadastro, usados nos arquivos CSV.
SECTOR_TYPE_LABELS = {
    SectorType.OPERATIONAL: "Operacional",
    SectorType.ADMINISTRATIVE: "Administrativo",
    SectorType.SUPPORT: "Suporte",
}


class SectorStatus(str, Enum):
    """Situacoes do setor no contrato (`Sector.status`)."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class SectorAlreadyInactiveError(Exception):
    """O setor ja esta inativo e nao pode ser inativado de novo."""


class SectorAlreadyActiveError(Exception):
    """O setor ja esta ativo e nao pode ser reativado (HTTP 409, `SECTOR_ALREADY_ACTIVE`)."""


class SectorPresence(str, Enum):
    """Valores da presenca do setor (`SectorPresence`), derivada dos tipos das
    propriedades vinculadas (ADR-017)."""

    HOTELS = "hotels"
    HEADQUARTERS = "headquarters"


@dataclass(frozen=True, slots=True)
class Sector:
    """Setor global da Rede Andrade, como Recepcao ou Governanca.

    A presenca e somente leitura e derivada: ela sai dos vinculos de setores por tipo de
    propriedade (`PUT /property-types/{type}/sectors`, ADR-017 e TASK-ORG-002) e nunca e
    gravada no setor. Ate a integracao com esses vinculos, ela e vazia. Nao existe
    exclusao de setor em producao (`RN-ORG-72`).

    `version` comeca em 1 e e incrementada em toda escrita. E o valor do `ETag` exigido
    em `If-Match` na edicao e na inativacao (ADR-017).
    """

    sector_id: str
    # Codigo interno gerado no cadastro; nao muda na edicao nem na inativacao (`RN-ORG-66`).
    code: str
    name: str
    type: SectorType
    status: SectorStatus
    presence: tuple[SectorPresence, ...]
    created_at: datetime
    updated_at: datetime
    version: int = 1

    @classmethod
    def new(
        cls,
        sector_id: str,
        name: str,
        sector_type: SectorType,
        created_at: datetime,
        code: str,
    ) -> Sector:
        """Cria um setor novo: ativo e sem presenca em propriedades (FEAT-ORG-003)."""

        return cls(
            sector_id=sector_id,
            code=code,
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

    def edited(self, name: str, sector_type: SectorType, updated_at: datetime) -> Sector:
        """Devolve o setor com os dados editaveis substituidos e a versao seguinte.

        A situacao, a presenca e os cargos nao mudam na edicao (`updateSector`).
        """

        return replace(
            self,
            name=name,
            type=sector_type,
            updated_at=updated_at,
            version=self.version + 1,
        )

    def inactivated(self, updated_at: datetime) -> Sector:
        """Devolve o setor inativo e com a versao seguinte; o historico e preservado."""

        if not self.is_active:
            raise SectorAlreadyInactiveError

        return replace(
            self,
            status=SectorStatus.INACTIVE,
            updated_at=updated_at,
            version=self.version + 1,
        )

    def activated(self, updated_at: datetime) -> Sector:
        """Devolve o setor ativo e com a versao seguinte (`RN-ORG-70`).

        So muda a situacao: nenhum vinculo anterior volta (`RN-ORG-71`), porque a presenca
        e derivada dos vinculos por tipo de propriedade, que a inativacao exigiu vazios.
        """

        if self.is_active:
            raise SectorAlreadyActiveError

        return replace(
            self,
            status=SectorStatus.ACTIVE,
            updated_at=updated_at,
            version=self.version + 1,
        )
