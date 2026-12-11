"""Bloqueio do login no Redis, compartilhado entre instancias (SPEC-003, T016; R1, R2, R6).

Chaves do data-model.md, todas pela impressao digital do e-mail (`fp`):
- `auth-api:login-failures:{fp}`: contagem, 900 s renovados a cada reserva;
- `auth-api:login-lock:{fp}`: fim do bloqueio em epoch ms, 300 s;
- `auth-api:login-lock-audit:{fp}`: marca de desbloqueio a auditar, 86.400 s;
- `auth-api:login-lock-notice:{fp}`: trava do e-mail de aviso, 3.600 s.

A reserva e a falha rodam em scripts Lua atomicos, para que a contagem nunca passe do
limite com instancias ou requisicoes simultaneas (SC-002). Toda excecao do cliente vira
`LoginLockoutUnavailableError` (fail closed, FR-006).
"""

from __future__ import annotations

import json
import math
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any

from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.domain.login_lockout import (
    LOGIN_UNLOCK_AUDIT_MARK_TTL_SECONDS,
    LoginFailureResult,
    LoginReservation,
    LoginReservationStatus,
    PendingUnlockAudit,
)

_UNAVAILABLE_MESSAGE = "Bloqueio do login indisponivel."


class RedisLoginLockout:
    # KEYS: contagem, bloqueio, marca. ARGV: limite, janela da contagem em segundos.
    # Devolve {estado, ms restantes do bloqueio, marca vencida ou ""}.
    _RESERVE_SCRIPT = """
local lock_ttl = redis.call("PTTL", KEYS[2])

if lock_ttl ~= -2 then
    return {"blocked", lock_ttl, ""}
end

local mark = redis.call("GET", KEYS[3]) or ""

if mark ~= "" then
    redis.call("DEL", KEYS[3])
end

local count = tonumber(redis.call("GET", KEYS[1]) or "0")

if count >= tonumber(ARGV[1]) then
    return {"exceeded", 0, mark}
end

redis.call("INCR", KEYS[1])
redis.call("EXPIRE", KEYS[1], tonumber(ARGV[2]))

return {"allowed", 0, mark}
"""

    # KEYS: contagem, bloqueio, marca. ARGV: limite, fim em epoch ms, duracao em ms,
    # marca (JSON), validade da marca em segundos. Devolve 1 se bloqueou.
    _REGISTER_FAILURE_SCRIPT = """
local count = tonumber(redis.call("GET", KEYS[1]) or "0")

if count < tonumber(ARGV[1]) then
    return 0
end

redis.call("SET", KEYS[2], ARGV[2], "PX", tonumber(ARGV[3]))
redis.call("SET", KEYS[3], ARGV[4], "EX", tonumber(ARGV[5]))
redis.call("DEL", KEYS[1])

return 1
"""

    # KEYS: contagem. Tira 1 sem renovar a expiracao; nunca cria nem deixa negativo.
    _RELEASE_SCRIPT = """
local count = tonumber(redis.call("GET", KEYS[1]) or "0")

if count <= 1 then
    redis.call("DEL", KEYS[1])
    return 0
end

return redis.call("DECR", KEYS[1])
"""

    # KEYS: bloqueio, contagem, marca. Devolve 1 se havia bloqueio.
    _CLEAR_SCRIPT = """
local had_lock = redis.call("DEL", KEYS[1])
redis.call("DEL", KEYS[2], KEYS[3])

return had_lock
"""

    def __init__(
        self,
        redis_client: Any,
        *,
        max_failures: int,
        duration_seconds: int,
        failure_window_seconds: int,
        notice_interval_seconds: int,
        clock: Callable[[], datetime] | None = None,
        key_prefix: str = "auth-api:",
    ) -> None:
        self._redis_client = redis_client
        self._max_failures = max_failures
        self._duration_seconds = duration_seconds
        self._failure_window_seconds = failure_window_seconds
        self._notice_interval_seconds = notice_interval_seconds
        self._clock = clock or (lambda: datetime.now(UTC))
        self._key_prefix = key_prefix

    @classmethod
    def from_url(cls, redis_url: str, **kwargs: Any) -> RedisLoginLockout:
        from redis import Redis

        return cls(Redis.from_url(redis_url, decode_responses=True), **kwargs)

    def reserve(self, fp: str) -> LoginReservation:
        try:
            status, lock_ttl_ms, mark = self._redis_client.eval(
                self._RESERVE_SCRIPT,
                3,
                self._failures_key(fp),
                self._lock_key(fp),
                self._unlock_mark_key(fp),
                self._max_failures,
                self._failure_window_seconds,
            )
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

        status = _text(status)
        pending_unlock = _parse_unlock_mark(_text(mark))

        if status == LoginReservationStatus.BLOCKED.value:
            lock_ttl_ms = int(lock_ttl_ms)
            # Sem expiracao (-1) nao deveria acontecer; vale a duracao inteira.
            remaining_ms = lock_ttl_ms if lock_ttl_ms > 0 else self._duration_seconds * 1000
            return LoginReservation(
                LoginReservationStatus.BLOCKED,
                retry_after_seconds=max(1, math.ceil(remaining_ms / 1000)),
            )

        if status == LoginReservationStatus.EXCEEDED.value:
            return LoginReservation(
                LoginReservationStatus.EXCEEDED,
                retry_after_seconds=self._duration_seconds,
                pending_unlock=pending_unlock,
            )

        return LoginReservation(LoginReservationStatus.ALLOWED, pending_unlock=pending_unlock)

    def register_failure(self, fp: str, user_id: str | None) -> LoginFailureResult:
        blocked_until = self._clock() + timedelta(seconds=self._duration_seconds)
        blocked_until_ms = int(blocked_until.timestamp() * 1000)
        mark = json.dumps({"userId": user_id, "blockedUntil": blocked_until_ms})

        try:
            blocked = self._redis_client.eval(
                self._REGISTER_FAILURE_SCRIPT,
                3,
                self._failures_key(fp),
                self._lock_key(fp),
                self._unlock_mark_key(fp),
                self._max_failures,
                blocked_until_ms,
                self._duration_seconds * 1000,
                mark,
                LOGIN_UNLOCK_AUDIT_MARK_TTL_SECONDS,
            )
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

        if int(blocked) != 1:
            return LoginFailureResult(blocked=False)

        return LoginFailureResult(blocked=True, blocked_until=blocked_until)

    def register_success(self, fp: str) -> None:
        try:
            self._redis_client.delete(self._failures_key(fp))
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

    def release(self, fp: str) -> None:
        try:
            self._redis_client.eval(self._RELEASE_SCRIPT, 1, self._failures_key(fp))
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

    def clear(self, fp: str) -> bool:
        try:
            had_lock = self._redis_client.eval(
                self._CLEAR_SCRIPT,
                3,
                self._lock_key(fp),
                self._failures_key(fp),
                self._unlock_mark_key(fp),
            )
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

        return int(had_lock) == 1

    def claim_notice(self, fp: str) -> bool:
        try:
            claimed = self._redis_client.set(
                self._notice_key(fp), "1", nx=True, ex=self._notice_interval_seconds
            )
        except Exception as exc:
            raise LoginLockoutUnavailableError(_UNAVAILABLE_MESSAGE) from exc

        return bool(claimed)

    def _failures_key(self, fp: str) -> str:
        return f"{self._key_prefix}login-failures:{fp}"

    def _lock_key(self, fp: str) -> str:
        return f"{self._key_prefix}login-lock:{fp}"

    def _unlock_mark_key(self, fp: str) -> str:
        return f"{self._key_prefix}login-lock-audit:{fp}"

    def _notice_key(self, fp: str) -> str:
        return f"{self._key_prefix}login-lock-notice:{fp}"


def _text(value: Any) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8")

    return str(value)


def _parse_unlock_mark(raw: str) -> PendingUnlockAudit | None:
    if not raw:
        return None

    data = json.loads(raw)
    user_id = data.get("userId") or None

    return PendingUnlockAudit(
        user_id=user_id,
        blocked_until=datetime.fromtimestamp(int(data["blockedUntil"]) / 1000, tz=UTC),
    )
