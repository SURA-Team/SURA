"""Port da unidade transacional da troca de senha (TASK-AUTH-039 e TASK-AUTH-032)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True, slots=True)
class PasswordChange:
    """Troca ja validada pelo servico.

    No primeiro acesso, `temporary_password_id` e a senha temporaria que conferiu com a
    senha atual (TASK-AUTH-039). Na sessao comum, `current_password_hash` e o hash da senha
    definitiva que conferiu (TASK-AUTH-032).
    """

    user_id: str
    # Sessao que pediu a troca; continua valida.
    session_id: str
    new_password_hash: str = field(repr=False)
    temporary_password_id: str | None = None
    current_password_hash: str | None = field(default=None, repr=False)

    @property
    def first_access(self) -> bool:
        return self.temporary_password_id is not None


@dataclass(frozen=True, slots=True)
class PasswordChangeOutcome:
    """Resultado da confirmacao; `completed` falso nao alterou nada."""

    completed: bool
    changed_at: datetime
    sessions_revoked: int = 0
    refresh_tokens_revoked: int = 0


class PasswordChangeUnit(Protocol):
    """Confirma a troca de uma vez: ou tudo muda, ou nada muda.

    Grava a senha definitiva e mantem a sessao atual ativa.

    - Primeiro acesso (ADR-026, RF-AUTH-26): tambem invalida a senha temporaria, tira a
      restricao da sessao atual e revoga as demais sessoes restritas, com os refresh tokens
      delas. Vale tambem para o convidado, que ainda nao tem senha definitiva.
    - Sessao comum (RF-AUTH-24): por enquanto, as demais sessoes nao mudam; o efeito sobre
      elas e da TASK-AUTH-032 (decisao de Eduardo Kipper de 2026-10-21).

    Devolve `completed` falso, sem alterar nada, se a senha conferida ou a sessao mudaram
    depois da validacao (reenvio, cancelamento, outra troca ou logout concorrente). Uma
    falha de persistencia sobe como excecao.
    """

    def complete(self, change: PasswordChange) -> PasswordChangeOutcome: ...
