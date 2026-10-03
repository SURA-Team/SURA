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

    # A rotacao nao faz parte deste contrato: ela so existe dentro da unidade
    # transacional de refresh (`SessionRefreshUnit`), junto da decisao sobre a sessao.

    def mark_reused_and_revoke_chain(
        self,
        refresh_token_id: str,
        reused_at: datetime,
    ) -> tuple[str, ...]:
        """Contem a cadeia de substituicao atingida por um reuse (TASK-AUTH-016, ADR-005).

        Marca o token apresentado como `REUSED`, percorre os descendentes alcancaveis
        por `replaced_by_token_id` e revoga os que ainda podem conceder renovacao.
        Devolve os `session_id` distintos atingidos, na ordem da cadeia, para que a
        aplicacao comprometa exatamente essas sessoes.

        A contencao segue a cadeia, e nunca o usuario ou o dispositivo inteiros:
        sessoes sem relacao com ela nao sao afetadas. Devolve tupla vazia quando o
        token apresentado nao existe.
        """
        ...

    def mark_revoked(self, refresh_token_id: str, revoked_at: datetime, reason: str) -> bool: ...

    def find_active_by_session(self, session_id: str) -> list[RefreshToken]: ...

    def revoke_all_by_session(self, session_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int: ...
