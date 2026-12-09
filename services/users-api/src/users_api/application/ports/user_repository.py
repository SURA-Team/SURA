"""Port de leitura das identidades de usuario."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from users_api.domain.user import UserIdentity


class UserRepository(Protocol):
    def find_by_email(self, email: str) -> UserIdentity | None: ...

    def get_by_id(self, user_id: str) -> UserIdentity | None: ...

    def names_by_ids(self, user_ids: Sequence[str]) -> dict[str, str | None]:
        """Nome de cada usuario encontrado, em qualquer situacao; None para quem ainda nao
        tem nome. Os identificadores inexistentes ficam de fora (SPEC-013: `lookupUsersByIds`
        e os responsaveis que ficam no 409, pesquisa D9)."""
        ...

    def official_links_by_ids(self, user_ids: Sequence[str]) -> dict[str, tuple[str, str]]:
        """Propriedade e cargo (`property_id`, `job_title_id`) do vinculo oficial vigente de
        cada usuario que tem vinculo. Quem nao tem vinculo, ou nao existe, fica de fora
        (SPEC-013, research D10)."""
        ...
