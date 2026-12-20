"""Consulta interna do vinculo oficial de um usuario, `getUserOfficialLink` (SPEC-020).

Chamada so por Estrutura Organizacional, para avaliar o escopo `property` das permissoes
`structures.*` de quem fez a requisicao (ADR-007). Devolve so identificadores, sem nomes
e sem dados pessoais.
"""

from __future__ import annotations

from users_api.application.errors import UserNotFoundError
from users_api.application.ports.official_link import (
    OfficialLinkRepository,
    UserOfficialLink,
)


class OfficialLinkQueries:
    def __init__(self, repository: OfficialLinkRepository) -> None:
        self._repository = repository

    def get(self, user_id: str) -> UserOfficialLink:
        found = self._repository.find(user_id)
        if found is None:
            raise UserNotFoundError

        return found
