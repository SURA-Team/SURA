"""Previa dos colaboradores de cada propriedade (SPEC-011, D5).

`listPropertyUserPreviews`, consumida por Estrutura Organizacional para os avatares do
card. So leitura.
"""

from __future__ import annotations

from collections.abc import Sequence

from users_api.application.permission_checks import resolve_reach
from users_api.application.ports.official_link import OfficialLinkRepository
from users_api.application.ports.user_link_repository import UserLinkRepository
from users_api.domain.permissions import USERS_READ, Principal
from users_api.domain.user import UserPreview


class PropertyUserPreviewQueries:
    def __init__(self, repository: UserLinkRepository, links: OfficialLinkRepository) -> None:
        self._repository = repository
        self._links = links

    def previews(
        self, principal: Principal, property_ids: Sequence[str], limit: int
    ) -> dict[str, tuple[UserPreview, ...]]:
        """Um item por propriedade no alcance, na ordem recebida, ainda que vazio.

        A propriedade fora do alcance nao aparece, sem 403: so quem nao tem
        `users.users.read` e recusado (FR-017).
        """

        reach = resolve_reach(principal, USERS_READ, self._links)
        # Os escopos `property` e `sector` ficam dentro da propriedade do vinculo.
        reachable = [
            property_id
            for property_id in dict.fromkeys(property_ids)
            if reach.unrestricted
            or (reach.link is not None and property_id == reach.link.property_id)
        ]
        found = (
            self._repository.preview_by_properties(reachable, limit, reach) if reachable else {}
        )

        return {property_id: found.get(property_id, ()) for property_id in reachable}
