"""Port de persistencia de refresh tokens."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from auth_api.domain.refresh_token import RefreshToken


class RefreshTokenRepository(Protocol):
    """Contrato esperado para persistencia de refresh tokens rotativos."""

    def save(self, refresh_token: RefreshToken) -> None: ...

    def find_by_hash(self, token_hash: str) -> RefreshToken | None: ...

    def find_active_by_hash(self, token_hash: str) -> RefreshToken | None: ...

    # A rotacao fica so na unidade de refresh (`SessionRefreshUnit`), junto da decisao sobre a sessao.

    def mark_reused_and_revoke_chain(
        self,
        refresh_token_id: str,
        reused_at: datetime,
    ) -> tuple[str, ...]:
        """Marca o token como REUSED e revoga os descendentes ainda ativos da cadeia (TASK-AUTH-016).

        Retorna as sessoes atingidas, na ordem da cadeia; tupla vazia se o token nao existe.
        """
        ...

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool: ...

    def find_active_by_session(self, session_id: str) -> list[RefreshToken]: ...

    def revoke_all_by_session(self, session_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int: ...
