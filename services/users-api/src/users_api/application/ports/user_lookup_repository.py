"""Port de leitura de `lookupUsersByIds`: `users` e `user_official_links` (SPEC-009, D4)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from users_api.domain.user import UserLookupRecord


class UserLookupRepository(Protocol):
    def find_by_ids(self, user_ids: Sequence[str]) -> dict[str, UserLookupRecord]:
        """Cada usuario encontrado, em qualquer situacao, pelo identificador; os inexistentes
        ficam de fora. O vinculo oficial vem nulo para quem nao tem."""
        ...
