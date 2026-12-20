"""Port do contador de codigos errados por e-mail (TASK-AUTH-027).

O contador existe para qualquer e-mail, cadastrado ou nao: e ele que faz a sexta
tentativa responder `PASSWORD_CODE_ATTEMPTS_EXCEEDED` igual para todos, sem revelar se
a conta existe (`RNF-SEG-07`). A chave e o fingerprint do e-mail, nunca o e-mail.
"""

from __future__ import annotations

from typing import Protocol


class PasswordCodeFailureCounterUnavailableError(RuntimeError):
    """O contador nao respondeu; a validacao do codigo e recusada (fail closed)."""


class PasswordCodeFailureCounter(Protocol):
    def failures(self, key: str) -> int: ...

    def record_failure(self, key: str, *, window_seconds: int) -> int:
        """Soma um erro; a janela comeca no primeiro erro depois do ultimo `reset`."""

    def reset(self, key: str) -> None: ...
