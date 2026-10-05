"""Circuit breaker simples para chamadas entre servicos.

A secao 5.4 do HLD geral exige circuit breaker quando uma dependencia pode causar
falha em cascata. Depois de `failure_threshold` falhas seguidas, o circuito abre e as
chamadas falham de imediato durante `reset_timeout_seconds`. Passado esse tempo, uma
chamada de teste e liberada: sucesso fecha o circuito, falha o reabre.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from threading import Lock


class CircuitOpenError(Exception):
    """O circuito esta aberto e a chamada nao foi feita."""


class CircuitBreaker:
    """Conta falhas seguidas e bloqueia chamadas enquanto o circuito estiver aberto."""

    def __init__(
        self,
        failure_threshold: int,
        reset_timeout_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if failure_threshold <= 0:
            raise ValueError("failure_threshold deve ser positivo.")
        if reset_timeout_seconds <= 0:
            raise ValueError("reset_timeout_seconds deve ser positivo.")

        self._failure_threshold = failure_threshold
        self._reset_timeout_seconds = reset_timeout_seconds
        self._clock = clock
        self._consecutive_failures = 0
        self._opened_at: float | None = None
        self._lock = Lock()

    @property
    def is_open(self) -> bool:
        with self._lock:
            return self._is_open_unlocked()

    def before_call(self) -> None:
        """Lanca CircuitOpenError quando o circuito esta aberto."""

        with self._lock:
            if self._is_open_unlocked():
                raise CircuitOpenError

    def record_success(self) -> None:
        with self._lock:
            self._consecutive_failures = 0
            self._opened_at = None

    def record_failure(self) -> None:
        with self._lock:
            self._consecutive_failures += 1
            if self._consecutive_failures >= self._failure_threshold:
                self._opened_at = self._clock()

    def _is_open_unlocked(self) -> bool:
        if self._opened_at is None:
            return False

        return self._clock() - self._opened_at < self._reset_timeout_seconds
