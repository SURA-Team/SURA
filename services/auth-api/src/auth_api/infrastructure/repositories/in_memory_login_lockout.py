"""Bloqueio do login em memoria, para desenvolvimento e testes (SPEC-003, T015).

Segue as mesmas regras do `RedisLoginLockout` e do data-model.md, com relogio injetavel.
Nao e compartilhado entre instancias: em ambiente com varias instancias, use o Redis.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from threading import RLock
from typing import Any

from auth_api.domain.login_lockout import (
    LOGIN_UNLOCK_AUDIT_MARK_TTL_SECONDS,
    LoginFailureResult,
    LoginReservation,
    LoginReservationStatus,
    PendingUnlockAudit,
)


class InMemoryLoginLockout:
    def __init__(
        self,
        *,
        max_failures: int,
        duration_seconds: int,
        failure_window_seconds: int,
        notice_interval_seconds: int,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._max_failures = max_failures
        self._duration_seconds = duration_seconds
        self._failure_window_seconds = failure_window_seconds
        self._notice_interval_seconds = notice_interval_seconds
        self._clock = clock or (lambda: datetime.now(UTC))
        self._lock = RLock()
        # Cada mapa guarda (valor, expira_em), como as chaves com expiracao do Redis.
        self._failures: dict[str, tuple[int, datetime]] = {}
        self._locks: dict[str, tuple[datetime, datetime]] = {}
        self._unlock_marks: dict[str, tuple[PendingUnlockAudit, datetime]] = {}
        self._notices: dict[str, tuple[bool, datetime]] = {}

    def reserve(self, fp: str) -> LoginReservation:
        with self._lock:
            now = self._clock()
            lock = self._get(self._locks, fp, now)

            if lock is not None:
                remaining = (lock - now).total_seconds()
                return LoginReservation(
                    LoginReservationStatus.BLOCKED,
                    retry_after_seconds=max(1, math.ceil(remaining)),
                )

            pending_unlock = self._get(self._unlock_marks, fp, now)
            self._unlock_marks.pop(fp, None)
            count = self._get(self._failures, fp, now) or 0

            if count >= self._max_failures:
                return LoginReservation(
                    LoginReservationStatus.EXCEEDED,
                    retry_after_seconds=self._duration_seconds,
                    pending_unlock=pending_unlock,
                )

            self._failures[fp] = (
                count + 1,
                now + timedelta(seconds=self._failure_window_seconds),
            )

            return LoginReservation(LoginReservationStatus.ALLOWED, pending_unlock=pending_unlock)

    def register_failure(self, fp: str, user_id: str | None) -> LoginFailureResult:
        with self._lock:
            now = self._clock()
            count = self._get(self._failures, fp, now) or 0

            if count < self._max_failures:
                return LoginFailureResult(blocked=False)

            blocked_until = now + timedelta(seconds=self._duration_seconds)
            self._locks[fp] = (blocked_until, blocked_until)
            self._unlock_marks[fp] = (
                PendingUnlockAudit(user_id=user_id, blocked_until=blocked_until),
                now + timedelta(seconds=LOGIN_UNLOCK_AUDIT_MARK_TTL_SECONDS),
            )
            self._failures.pop(fp, None)

            return LoginFailureResult(blocked=True, blocked_until=blocked_until)

    def register_success(self, fp: str) -> None:
        with self._lock:
            self._failures.pop(fp, None)

    def release(self, fp: str) -> None:
        with self._lock:
            now = self._clock()
            entry = self._failures.get(fp)
            count = self._get(self._failures, fp, now)

            if entry is None or not count:
                return

            if count <= 1:
                self._failures.pop(fp, None)
                return

            # A devolucao nao renova a expiracao, como o DECR do Redis.
            self._failures[fp] = (count - 1, entry[1])

    def clear(self, fp: str) -> bool:
        with self._lock:
            had_lock = self._get(self._locks, fp, self._clock()) is not None
            self._locks.pop(fp, None)
            self._failures.pop(fp, None)
            self._unlock_marks.pop(fp, None)

            return had_lock

    def claim_notice(self, fp: str) -> bool:
        with self._lock:
            now = self._clock()

            if self._get(self._notices, fp, now) is not None:
                return False

            self._notices[fp] = (True, now + timedelta(seconds=self._notice_interval_seconds))

            return True

    @staticmethod
    def _get(entries: dict[str, tuple[Any, datetime]], fp: str, now: datetime) -> Any:
        entry = entries.get(fp)

        if entry is None:
            return None

        if now >= entry[1]:
            entries.pop(fp, None)
            return None

        return entry[0]
