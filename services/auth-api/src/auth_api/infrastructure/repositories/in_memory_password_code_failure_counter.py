"""Contador em memoria de codigos errados por e-mail, para desenvolvimento e testes."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from threading import RLock


class InMemoryPasswordCodeFailureCounter:
    def __init__(self, clock: Callable[[], datetime] | None = None) -> None:
        self._entries: dict[str, tuple[int, datetime]] = {}
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = RLock()

    def failures(self, key: str) -> int:
        with self._lock:
            return self._current(key)[0]

    def record_failure(self, key: str, *, window_seconds: int) -> int:
        with self._lock:
            count, expires_at = self._current(key)

            if count == 0:
                expires_at = self._clock() + timedelta(seconds=window_seconds)

            self._entries[key] = (count + 1, expires_at)

            return count + 1

    def reset(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)

    def _current(self, key: str) -> tuple[int, datetime]:
        entry = self._entries.get(key)

        if entry is None or self._clock() >= entry[1]:
            self._entries.pop(key, None)
            return 0, self._clock()

        return entry
