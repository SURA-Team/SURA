"""Port da credencial local do usuario (ADR-025, TASK-AUTH-030)."""

from __future__ import annotations

from typing import Protocol

from auth_api.domain.user import UserCredential


class CredentialRepository(Protocol):
    """Hash da senha e papeis temporarios, por identificador do Servico de Usuarios."""

    def get_by_id(self, user_id: str) -> UserCredential | None: ...

    def save(self, credential: UserCredential) -> None: ...
