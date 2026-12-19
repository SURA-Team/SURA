"""Port de leitura dos vinculos oficiais por propriedade e por setor (ADR-016)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from users_api.domain.invitation_target import InvitationTarget
from users_api.domain.user import UserLink


@dataclass(frozen=True, slots=True)
class UserLinkPage:
    items: tuple[UserLink, ...]
    total_items: int


class UserLinkRepository(Protocol):
    """Le os vinculos oficiais; colaborador e quem esta em `COLLABORATOR_STATUSES`."""

    def list_by_property(
        self, property_id: str, offset: int, limit: int, sector_id: str | None = None
    ) -> UserLinkPage:
        """Uma pagina dos colaboradores da propriedade, por nome e, sem nome, por ultimo;
        com `sector_id`, so os do setor (SPEC-009)."""
        ...

    def list_named_by_property(
        self, property_id: str, sector_id: str | None = None
    ) -> tuple[UserLink, ...]:
        """Todos os colaboradores com nome da propriedade, e do setor quando informado, na
        ordem de `list_by_property`. E a base da busca por nome, filtrada na aplicacao para
        ignorar acento sem a extensao `unaccent` (SPEC-009, D5)."""
        ...

    def count_by_properties(self, property_ids: Sequence[str]) -> Mapping[str, tuple[int, int]]:
        """Colaboradores e convites pendentes de cada propriedade informada."""
        ...

    def count_by_targets(self, targets: Sequence[InvitationTarget]) -> list[tuple[int, int]]:
        """Colaboradores e convites pendentes de cada alvo, na ordem recebida (SPEC-010, D4)."""
        ...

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
