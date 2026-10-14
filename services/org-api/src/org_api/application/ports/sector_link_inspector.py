"""Port de consulta aos vinculos que impedem a inativacao do setor (`RN-ORG-61` a `RN-ORG-64`)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class SectorBlockingLinks:
    """Vinculos ativos do setor, nos campos de `details` do `SECTOR_HAS_LINKED_USERS`.

    `property_types` sao os tipos de propriedade vinculados ao setor (ADR-017).
    As contagens sao de usuarios ativos, convites pendentes e responsabilidades ativas.
    """

    property_types: tuple[str, ...] = ()
    linked_users_count: int = 0
    pending_invitations_count: int = 0
    active_responsibilities_count: int = 0

    @property
    def any(self) -> bool:
        return bool(
            self.property_types
            or self.linked_users_count
            or self.pending_invitations_count
            or self.active_responsibilities_count
        )


class SectorLinkInspector(Protocol):
    """Informa os vinculos ativos de um setor."""

    def find_blocking_links(self, sector_id: str) -> SectorBlockingLinks: ...
