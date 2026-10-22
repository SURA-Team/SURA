"""Port de leitura dos vinculos oficiais por propriedade e por setor (ADR-016)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from users_api.domain.user import UserLink


@dataclass(frozen=True, slots=True)
class UserLinkPage:
    items: tuple[UserLink, ...]
    total_items: int


class UserLinkRepository(Protocol):
    """Le os vinculos oficiais; colaborador e quem esta em `COLLABORATOR_STATUSES`."""

    def list_by_property(self, property_id: str, offset: int, limit: int) -> UserLinkPage: ...

    def count_by_properties(self, property_ids: Sequence[str]) -> Mapping[str, int]: ...

    def count_by_sectors_and_properties(
        self, sector_ids: Sequence[str], property_ids: Sequence[str]
    ) -> Mapping[tuple[str, str], tuple[int, int]]:
        """Colaboradores e convites pendentes de cada par (setor, propriedade) com algum
        deles; o par sem nenhum nao aparece (TASK-USER-012)."""
        ...

    def job_titles_by_properties(
        self, property_ids: Sequence[str]
    ) -> Mapping[str, tuple[str, ...]]:
        """Cargos distintos dos colaboradores de cada propriedade, em ordem crescente; a
        propriedade sem colaborador nao aparece (TASK-USER-012)."""
        ...
