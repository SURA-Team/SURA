"""Rate limiter Redis para runtime Docker/processos compartilhados."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from auth_api.domain.rate_limit import RateLimitResult


class RedisRateLimiter:
    """Rate limiter por janela deslizante usando sorted sets no Redis."""

    _HIT_SCRIPT = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local window_seconds = tonumber(ARGV[3])
local max_requests = tonumber(ARGV[4])
local member = ARGV[5]
local window_start_ms = now_ms - window_ms

redis.call("ZREMRANGEBYSCORE", key, "-inf", window_start_ms)

local current_count = tonumber(redis.call("ZCARD", key))

if current_count >= max_requests then
    local oldest = redis.call("ZRANGE", key, 0, 0, "WITHSCORES")
    local retry_after_seconds = 1

    if oldest[2] ~= nil then
        retry_after_seconds = math.floor((tonumber(oldest[2]) + window_ms - now_ms) / 1000)

        if retry_after_seconds < 1 then
            retry_after_seconds = 1
        end
    end

    redis.call("EXPIRE", key, window_seconds)

    return {0, max_requests, 0, retry_after_seconds}
end

redis.call("ZADD", key, now_ms, member)
redis.call("EXPIRE", key, window_seconds)

return {1, max_requests, max_requests - current_count - 1, 0}
"""

    def __init__(self, redis_client: Any, *, key_prefix: str = "auth-api:rate-limit:") -> None:
        self._redis_client = redis_client
        self._key_prefix = key_prefix

    @classmethod
    def from_url(cls, redis_url: str) -> RedisRateLimiter:
        """Cria o limiter usando o cliente oficial redis-py."""

        try:
            from redis import Redis
        except ImportError as exc:  # pragma: no cover - depende do ambiente instalado
            raise RuntimeError(
                "O pacote 'redis' e obrigatorio quando RATE_LIMIT_BACKEND=redis."
            ) from exc

        return cls(Redis.from_url(redis_url, decode_responses=True))

    def hit(
        self,
        key: str,
        *,
        max_requests: int,
        window_seconds: int,
        current_time: datetime | None = None,
    ) -> RateLimitResult:
        """Contabiliza uma tentativa e informa se ainda esta dentro do limite."""

        now = current_time or datetime.now(UTC)
        now_ms = _to_epoch_milliseconds(now)
        redis_key = f"{self._key_prefix}{key}"
        member = f"{now_ms}:{uuid4().hex}"

        result = self._redis_client.eval(
            self._HIT_SCRIPT,
            1,
            redis_key,
            now_ms,
            window_seconds * 1000,
            window_seconds,
            max_requests,
            member,
        )
        allowed, limit, remaining, retry_after_seconds = [int(value) for value in result]

        return RateLimitResult(
            allowed=bool(allowed),
            limit=limit,
            remaining=remaining,
            retry_after_seconds=retry_after_seconds,
        )


def _to_epoch_milliseconds(value: datetime) -> int:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)

    return int(value.astimezone(UTC).timestamp() * 1000)
