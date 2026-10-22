"""Port de leitura de usuarios para o detalhe e a listagem (TASK-USER-006)."""

from __future__ import annotations

from typing import Protocol

from users_api.domain.user_query import UserPage, UserRecord, UserSearch


class UserDirectory(Protocol):
    def get(self, user_id: str) -> UserRecord | None:
        """O usuario, inclusive o inativo. None se nao existe ou se e um convidado cujo
        primeiro envio nao foi concluido, porque ele ainda nao foi apresentado como criado."""
        ...

    def list(self, search: UserSearch, offset: int, limit: int) -> UserPage:
        """Pagina dos usuarios que atendem a busca, na ordem pedida, e o total. O convidado
        sem envio concluido fica de fora, como em `get`."""
        ...
