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
class PasswordResetIssue:
    """Resultado da emissao de um novo codigo.

    `issued` e falso quando o ultimo pedido ainda esta dentro do intervalo de reenvio.
    """

    issued: bool
    revoked_previous: int = 0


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

    def issue(
        self,
        reset_request: PasswordResetRequest,
        *,
        reason: str,
        resend_interval_seconds: int,
    ) -> PasswordResetIssue:
        """Revoga as credenciais ativas do usuario e grava a nova solicitacao."""

    def verify_code(
        self,
        user_id: str,
        code_hash: str,
        *,
        current_time: datetime,
        reset_token_hash: str,
        reset_token_ttl_seconds: int,
    ) -> CodeVerification: ...

    def consume_reset_token(
        self,
        reset_token_hash: str,
        *,
        current_time: datetime,
    ) -> ResetTokenConsumption: ...

    def revoke(self, request_id: str, *, revoked_at: datetime, reason: str) -> bool: ...

    def revoke_active_by_user(self, user_id: str, *, revoked_at: datetime, reason: str) -> int: ...

    def list_by_user(self, user_id: str) -> list[PasswordResetRequest]: ...
