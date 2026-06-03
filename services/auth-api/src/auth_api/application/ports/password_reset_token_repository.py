"""Port de persistencia de tokens de reset de senha."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from auth_api.domain.password_reset_token import PasswordResetToken


class PasswordResetTokenRepository(Protocol):
    """Contrato esperado para persistencia de reset tokens por hash."""

    def save(self, reset_token: PasswordResetToken) -> None: ...

    def find_by_hash(self, token_hash: str) -> PasswordResetToken | None: ...

    def find_active_by_hash(self, token_hash: str) -> PasswordResetToken | None: ...

    def find_active_by_user(self, user_id: str) -> list[PasswordResetToken]: ...

    def mark_used(self, reset_token_id: str, used_at: datetime) -> bool: ...

    def mark_expired(self, reset_token_id: str, expired_at: datetime) -> bool: ...

    def mark_revoked(self, reset_token_id: str, revoked_at: datetime, reason: str) -> bool: ...

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int: ...

    def increment_attempt_count(self, reset_token_id: str, attempted_at: datetime) -> bool: ...
