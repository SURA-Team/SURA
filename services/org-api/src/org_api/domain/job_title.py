"""Entidade Cargo do catalogo de Estrutura Organizacional (ADR-020).

O cargo e organizacional e nao se confunde com o papel de autorizacao (`role`, ADR-013).
O catalogo e unico em todo o SURA: o cargo nao pertence a um setor, e os setores o
escolhem no catalogo.

`JobTitleRef` e a referencia (identificador e nome) que o setor devolve.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from enum import Enum

# Formato provisorio do codigo, igual ao exemplo do contrato (`CAR-0001`). O contrato
# marca o formato como PENDENTE (RN-ORG-109 pede o padrao de identificacao do projeto).
JOB_TITLE_CODE_PREFIX = "CAR"


def format_job_title_code(number: int) -> str:
    """Monta o codigo interno a partir do numero da sequencia, como `CAR-0001`."""

    return f"{JOB_TITLE_CODE_PREFIX}-{number:04d}"


def normalize_job_title_name(name: str) -> str:
    """Chave de comparacao do nome: sem acentos, sem caixa e sem espacos repetidos.

    Serve para recusar "Recepcionista" e " recepcionísta " como nomes diferentes
    (`RN-ORG-78` e `RN-ORG-81`).
    """

    decomposed = unicodedata.normalize("NFKD", name)
    without_accents = "".join(char for char in decomposed if not unicodedata.combining(char))

    return " ".join(without_accents.casefold().split())


class JobTitleStatus(str, Enum):
    """Situacoes de cargo do contrato (`JobTitleStatus`)."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class JobTitleAlreadyActiveError(Exception):
    """O cargo ja esta ativo (HTTP 409, `JOB_TITLE_ALREADY_ACTIVE`)."""


class JobTitleAlreadyInactiveError(Exception):
    """O cargo ja esta inativo (HTTP 409, `JOB_TITLE_ALREADY_INACTIVE`)."""


@dataclass(frozen=True, slots=True)
class JobTitleData:
    """Dados editaveis do cargo, informados no cadastro e na edicao.

    O codigo e a situacao ficam de fora: o codigo e gerado pelo sistema e a situacao
    muda por rotas proprias.
    """

    name: str
    description: str | None = None


@dataclass(frozen=True, slots=True)
class JobTitle:
    """Cargo do catalogo, ativo ou inativo.

    O cargo inativo continua consultavel e listavel por filtro (`RN-ORG-99` e
    `RN-ORG-167`), mas nao pode ser escolhido em novos vinculos (`RN-ORG-98`).
    """

    job_title_id: str
    code: str
    data: JobTitleData
    status: JobTitleStatus
    created_at: datetime
    updated_at: datetime
    # Cargo superior na arvore de cargos (ADR-030); nulo no topo. O cargo nasce no topo,
    # e a definicao do superior (`updateJobTitleParent`) ainda nao existe no servico.
    parent_job_title_id: str | None = None

    @classmethod
    def new(
        cls,
        job_title_id: str,
        code: str,
        data: JobTitleData,
        created_at: datetime,
    ) -> JobTitle:
        """Cria o cargo ativo, como pede a `RN-ORG-106`."""

        return cls(
            job_title_id=job_title_id,
            code=code,
            data=data,
            status=JobTitleStatus.ACTIVE,
            created_at=created_at,
            updated_at=created_at,
        )

    @property
    def name(self) -> str:
        return self.data.name

    @property
    def name_key(self) -> str:
        return normalize_job_title_name(self.data.name)

    @property
    def is_active(self) -> bool:
        return self.status is JobTitleStatus.ACTIVE

    def with_data(self, data: JobTitleData, updated_at: datetime | None = None) -> JobTitle:
        """Retorna o cargo com nome e descricao substituidos; codigo e situacao ficam."""

        return replace(self, data=data, updated_at=updated_at or datetime.now(UTC))

    def activate(self, updated_at: datetime | None = None) -> JobTitle:
        """Retorna o cargo ativo; recusa quando ele ja esta ativo."""

        if self.is_active:
            raise JobTitleAlreadyActiveError

        return replace(
            self,
            status=JobTitleStatus.ACTIVE,
            updated_at=updated_at or datetime.now(UTC),
        )

    def inactivate(self, updated_at: datetime | None = None) -> JobTitle:
        """Retorna o cargo inativo; recusa quando ele ja esta inativo."""

        if not self.is_active:
            raise JobTitleAlreadyInactiveError

        return replace(
            self,
            status=JobTitleStatus.INACTIVE,
            updated_at=updated_at or datetime.now(UTC),
        )


@dataclass(frozen=True, slots=True)
class JobTitleRef:
    """Cargo resolvido pelo catalogo: identificador e nome."""

    job_title_id: str
    name: str
