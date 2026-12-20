"""Ports da inativacao de usuario (TASK-USER-002)."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from users_api.domain.inactivation import InactivatedUser


class InactivationRepository(Protocol):
    def check(self, user_id: str) -> bool:
        """As recusas de `start`, sem alterar nada (SPEC-013, pesquisa D5).

        Verdadeiro quando ha uma inativacao pendente a retomar. Lanca UserNotFoundError,
        UserAlreadyInactiveError, UserInvalidStateError ou AdminMinimumError.
        """
        ...

    def start(self, user_id: str, reason: str, now: datetime) -> InactivatedUser:
        """Persiste a situacao inativa com a revogacao pendente, ou retoma a pendente.

        Lanca UserNotFoundError, UserAlreadyInactiveError, UserInvalidStateError ou
        AdminMinimumError sem alterar nada.
        """
        ...

    def confirm_revocation(self, inactivation_id: str, now: datetime) -> None: ...


class SessionRevoker(Protocol):
    def revoke_all(self, user_id: str, idempotency_key: str, correlation_id: str | None) -> None:
        """Revoga todas as sessoes do usuario; lanca SessionRevocationUnavailableError."""
        ...
