"""Contador Redis de codigos errados por e-mail, compartilhado entre instancias."""

from __future__ import annotations

from typing import Any

from auth_api.application.ports.password_code_failure_counter import (
    PasswordCodeFailureCounterUnavailableError,
)


class RedisPasswordCodeFailureCounter:
    """`INCR` com expiracao definida no primeiro erro, num unico script atomico."""

    _RECORD_SCRIPT = """
local count = redis.call("INCR", KEYS[1])

if count == 1 then
    redis.call("EXPIRE", KEYS[1], tonumber(ARGV[1]))
end

return count
"""

    def __init__(
        self,
        redis_client: Any,
        *,
        key_prefix: str = "auth-api:password-code-failures:",
    ) -> None:
        self._redis_client = redis_client
        self._key_prefix = key_prefix

    @classmethod
    def from_url(cls, redis_url: str) -> RedisPasswordCodeFailureCounter:
        from redis import Redis

        return cls(Redis.from_url(redis_url, decode_responses=True))

    def failures(self, key: str) -> int:
        try:
            value = self._redis_client.get(self._key(key))
        except Exception as exc:
            raise PasswordCodeFailureCounterUnavailableError(
                "Contador de codigos indisponivel."
            ) from exc

        return int(value or 0)

    def record_failure(self, key: str, *, window_seconds: int) -> int:
        try:
            return int(
                self._redis_client.eval(self._RECORD_SCRIPT, 1, self._key(key), window_seconds)
            )
        except Exception as exc:
            raise PasswordCodeFailureCounterUnavailableError(
                "Contador de codigos indisponivel."
            ) from exc

    def reset(self, key: str) -> None:
        try:
            self._redis_client.delete(self._key(key))
        except Exception as exc:
            raise PasswordCodeFailureCounterUnavailableError(
                "Contador de codigos indisponivel."
            ) from exc

    def _key(self, key: str) -> str:
        return f"{self._key_prefix}{key}"
