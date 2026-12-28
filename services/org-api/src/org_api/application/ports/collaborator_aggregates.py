"""Port das contagens e previas de colaboradores das telas (SPEC-011, D1, D5 e D6).

Quem ocupa cada cargo e dado do Servico de Usuarios (ADR-001 e ADR-016).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol


class AggregateUnavailableError(Exception):
    """O Servico de Usuarios nao respondeu: o numero fica indisponivel."""


class AggregateOutOfReachError(Exception):
    """O Servico de Usuarios recusou com `FORBIDDEN`: o numero fica fora do alcance."""


@dataclass(frozen=True, slots=True)
class JobTitleLinkCount:
    linked_users_count: int
    properties_count: int


@dataclass(frozen=True, slots=True)
class UserPreview:
    user_id: str
    name: str
    # Ausente na previa por propriedade, em que ja e conhecida.
    property_id: str | None = None


@dataclass(frozen=True, slots=True)
class JobTitlePreview:
    items: tuple[UserPreview, ...]
    # Ausente com `users.users.read` so com escopo (ADR-007).
    total_count: int | None


class CollaboratorAggregates(Protocol):
    """Consultas em nome de quem faz a requisicao.

    Lancam AggregateUnavailableError ou AggregateOutOfReachError.
    """

    def count_by_job_titles(
        self, job_title_ids: Sequence[str], sector_id: str | None = None
    ) -> Mapping[str, JobTitleLinkCount]: ...

    def preview_job_title(self, job_title_id: str) -> JobTitlePreview: ...

    def preview_properties(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, tuple[UserPreview, ...]]: ...
