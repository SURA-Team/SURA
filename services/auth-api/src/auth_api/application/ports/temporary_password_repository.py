"""Port da senha temporaria do convite (ADR-026, TASK-AUTH-037)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from auth_api.domain.temporary_password import TemporaryPassword


class TemporaryPasswordRepository(Protocol):
    def find_by_idempotency_key(self, user_id: str, idempotency_key: str) -> TemporaryPassword | None:
        """Emissao feita com esta chave, valida ou nao."""
        ...

    def find_active(self, user_id: str) -> TemporaryPassword | None:
        """Emissao vigente (nao invalidada), vencida ou nao."""
        ...

    def issue(
        self,
        temporary_password: TemporaryPassword,
        before_commit: Callable[[], None],
    ) -> TemporaryPassword:
        """Grava a emissao, invalida a anterior e garante a credencial do usuario.

        Tudo numa so transacao: `before_commit` (o envio do e-mail) roda antes da
        confirmacao, e uma excecao nele desfaz tudo, sem senha nova valida. Se outra
        emissao com a mesma chave ja existir, devolve essa, sem chamar `before_commit`.
        """
        ...

    def invalidate_active(self, user_id: str, invalidated_at: datetime, reason: str) -> int:
        """Invalida a emissao vigente; devolve quantas foram invalidadas (0 ou 1)."""
        ...
