"""Port de leitura de usuarios para o detalhe e a listagem (TASK-USER-006)."""

from __future__ import annotations

from typing import Protocol

from users_api.domain.user_query import UserRecord


class UserDirectory(Protocol):
    def get(self, user_id: str) -> UserRecord | None:
        """O usuario, inclusive o inativo. None se nao existe ou se e um convidado cujo
        primeiro envio nao foi concluido, porque ele ainda nao foi apresentado como criado."""
        ...
