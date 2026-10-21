"""Port da unidade transacional da troca de senha no primeiro acesso (TASK-AUTH-039)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class FirstAccessPasswordChange:
    """Troca ja validada: a senha atual conferiu com a senha temporaria informada."""

    user_id: str
    # Sessao restrita que pediu a troca; continua valida, sem a restricao.
    session_id: str
    temporary_password_id: str
    new_password_hash: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class FirstAccessPasswordChangeOutcome:
    """Resultado da confirmacao; `completed` falso nao alterou nada."""

    completed: bool
    changed_at: datetime
    sessions_revoked: int = 0
    refresh_tokens_revoked: int = 0


class FirstAccessPasswordChangeUnit(Protocol):
    """Confirma a troca de uma vez: ou tudo muda, ou nada muda (ADR-026, RF-AUTH-26).

    Grava a senha definitiva (inclusive quando o convidado ainda nao tem uma), invalida a
    senha temporaria, tira a restricao da sessao atual e revoga as demais sessoes restritas
    do usuario, com os refresh tokens delas. Devolve `completed` falso, sem alterar nada,
    se a senha temporaria ou a sessao mudaram depois da validacao (reenvio, cancelamento ou
    logout concorrente). Uma falha de persistencia sobe como excecao.
    """

    def complete(self, change: FirstAccessPasswordChange) -> FirstAccessPasswordChangeOutcome: ...
