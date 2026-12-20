"""Sequencia de codigos em memoria, para testes e ambiente local."""

from __future__ import annotations

from threading import Lock


class InMemoryCodeSequence:
    """Contador que comeca em 1 e nunca devolve um numero ja entregue."""

    def __init__(self, last_value: int = 0) -> None:
        self._last_value = last_value
        self._lock = Lock()

    def next_value(self) -> int:
        with self._lock:
            self._last_value += 1
            return self._last_value
