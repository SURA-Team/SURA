"""Port de leitura do diretorio de colaboradores do Chat (SPEC-022).

Nao confundir com `UserDirectory`, do detalhe e da listagem de usuarios (TASK-USER-006).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from users_api.domain.user import UserDirectoryEntry


class ChatDirectory(Protocol):
    def list_active(self, property_id: str | None = None) -> tuple[UserDirectoryEntry, ...]:
        """Os usuarios com situacao `active`, sem ordem garantida. Com `property_id`, so
        os cujo vinculo oficial vigente e dessa propriedade (SPEC-035)."""
        ...

    def find_by_ids(self, user_ids: Sequence[str]) -> tuple[UserDirectoryEntry, ...]:
        """Os usuarios encontrados entre `user_ids`, em qualquer situacao e sem ordem
        garantida; o identificador sem usuario nao aparece."""
        ...
