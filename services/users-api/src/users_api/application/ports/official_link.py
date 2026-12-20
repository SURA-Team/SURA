"""Porta do vinculo oficial de um usuario (SPEC-020).

Usada para montar o alcance do escopo de quem faz a requisicao (ADR-007) e pela
operacao interna `getUserOfficialLink`. Fica fora do `TransferRepository`, que continua
so com a transferencia.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from users_api.domain.user_query import OfficialLinkIds


@dataclass(frozen=True, slots=True)
class UserOfficialLink:
    """Usuario existente e o vinculo oficial vigente; `link` nulo se ele nao tem vinculo,
    como o administrador inicial (ADR-030) e o inativo (RN-USER-82)."""

    user_id: str
    link: OfficialLinkIds | None


class OfficialLinkRepository(Protocol):
    def find(self, user_id: str) -> UserOfficialLink | None:
        """Vinculo oficial do usuario; None se o usuario nao existe."""
        ...
