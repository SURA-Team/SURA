"""Port de persistencia de sessoes."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from auth_api.domain.session import Session


class SessionRepository(Protocol):
    """Contrato esperado para persistencia de sessoes de usuario."""

    def save(self, session: Session) -> None: ...

    def get_by_id(self, session_id: str) -> Session | None: ...

    def get_active_by_id(self, session_id: str) -> Session | None: ...

    def mark_expired_if_due(self, session_id: str, now: datetime) -> bool:
        """Expira a sessao somente se, no momento da escrita, ela ainda estiver vencida.

        A transicao `ACTIVE -> EXPIRED` nao pode ser baseada numa leitura antiga: uma
        atividade mais recente pode ter tornado a sessao valida de novo, e outra
        requisicao pode ja ter feito a mesma transicao. Ganha somente quando o status
        ainda e `ACTIVE` e a sessao esta vencida por inatividade ou pelo teto em `now`.

        Retorna True apenas para a chamada que efetivou a transicao. Retorna False em
        qualquer outro caso, inclusive sessao inexistente, ja encerrada por qualquer
        motivo, ou ainda valida. Nunca altera `REVOKED`, `COMPROMISED` ou `LOGGED_OUT`.
        """
        ...

    def revoke(self, session_id: str, reason: str) -> bool: ...

    def revoke_active_by_user(self, user_id: str, revoked_at: datetime, reason: str) -> int: ...

    def revoke_active_by_device(self, device_id: str, revoked_at: datetime, reason: str) -> int: ...

    def mark_logged_out(self, session_id: str, reason: str) -> bool: ...

    def mark_compromised(self, session_id: str, reason: str) -> bool: ...

    def update_last_activity(self, session_id: str, at: datetime) -> bool:
        """Avanca o instante de ultima atividade da sessao (TASK-AUTH-015).

        Retorna True somente quando o valor foi efetivamente avancado. Retorna
        False quando a sessao nao existe, nao esta `ACTIVE`, ou quando `at` e igual
        ou anterior ao valor ja gravado: `last_activity_at` nunca retrocede.
        """
        ...
