"""Port de leitura dos vinculos oficiais de colaboradores por propriedade (ADR-016)."""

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
    """Le apenas os colaboradores, conforme `COLLABORATOR_STATUSES`."""

    def list_by_property(self, property_id: str, offset: int, limit: int) -> UserLinkPage: ...

    def count_by_properties(self, property_ids: Sequence[str]) -> Mapping[str, int]: ...
