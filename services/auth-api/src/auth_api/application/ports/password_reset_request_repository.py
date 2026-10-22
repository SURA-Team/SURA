"""Port de persistencia das solicitacoes de recuperacao de senha (TASK-AUTH-027)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from auth_api.domain.password_reset_request import (
    CodeVerificationOutcome,
    PasswordResetRequest,
    ResetTokenOutcome,
)


@dataclass(frozen=True, slots=True)
class CodeVerification:
    outcome: CodeVerificationOutcome
    request: PasswordResetRequest | None = None


@dataclass(frozen=True, slots=True)
class ResetTokenConsumption:
    outcome: ResetTokenOutcome
    request: PasswordResetRequest | None = None


class PasswordResetRequestRepository(Protocol):
    """Cada operacao decide e grava em uma unica transacao, sem valor bruto."""

    def add(self, reset_request: PasswordResetRequest) -> None: ...

    def revoke_previous(
        self,
        reset_request: PasswordResetRequest,
        *,
        revoked_at: datetime,
        reason: str,
    ) -> int:
        """Revoga as solicitacoes do usuario anteriores a `reset_request`."""

    def verify_code(
        self,
        user_id: str,
        code_hash: str,
        *,
        current_time: datetime,
        reset_token_hash: str,
        reset_token_ttl_seconds: int,
    ) -> CodeVerification: ...

    def find_by_reset_token(self, reset_token_hash: str) -> PasswordResetRequest | None:
        """Leitura sem trava, so para saber o usuario antes de consumir o token."""

    def consume_reset_token(
        self,
        reset_token_hash: str,
        *,
        current_time: datetime,
    ) -> ResetTokenConsumption: ...

    def revoke(self, request_id: str, *, revoked_at: datetime, reason: str) -> bool: ...

    def revoke_active_by_user(self, user_id: str, *, revoked_at: datetime, reason: str) -> int: ...

    def list_by_user(self, user_id: str) -> list[PasswordResetRequest]: ...
