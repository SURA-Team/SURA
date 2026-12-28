from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from auth_api.infrastructure.repositories.redis_rate_limiter import RedisRateLimiter


@dataclass
class FakeRedisClient:
    hits_by_key: dict[str, list[tuple[int, str]]] = field(default_factory=dict)
    expirations_by_key: dict[str, int] = field(default_factory=dict)

    def eval(
        self,
        script: str,
        numkeys: int,
        key: str,
        now_ms: int,
        window_ms: int,
        window_seconds: int,
        max_requests: int,
        member: str,
    ) -> list[int]:
        del script

        assert numkeys == 1

        window_start_ms = now_ms - window_ms
        hits = [
            (score, hit_member)
            for score, hit_member in self.hits_by_key.get(key, [])
            if score > window_start_ms
        ]

        if len(hits) >= max_requests:
            oldest_score = min(score for score, _ in hits)
            retry_after = max(1, int((oldest_score + window_ms - now_ms) / 1000))
            self.hits_by_key[key] = hits
            self.expirations_by_key[key] = window_seconds

            return [0, max_requests, 0, retry_after]

        hits.append((now_ms, member))
        self.hits_by_key[key] = hits
        self.expirations_by_key[key] = window_seconds

        return [1, max_requests, max_requests - len(hits), 0]


def test_HitPermiteRequisicoesDentroDoLimiteNoRedis() -> None:
    redis_client = FakeRedisClient()
    rate_limiter = RedisRateLimiter(redis_client)
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    primeiro = rate_limiter.hit(
        "login:127.0.0.1:alice@example.com",
        max_requests=2,
        window_seconds=60,
        current_time=now,
    )
    segundo = rate_limiter.hit(
        "login:127.0.0.1:alice@example.com",
        max_requests=2,
        window_seconds=60,
        current_time=now + timedelta(seconds=1),
    )

    assert primeiro.allowed is True
    assert primeiro.remaining == 1
    assert segundo.allowed is True
    assert segundo.remaining == 0


def test_HitBloqueiaQuandoLimiteRedisEExcedido() -> None:
    rate_limiter = RedisRateLimiter(FakeRedisClient())
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    rate_limiter.hit("refresh:127.0.0.1", max_requests=1, window_seconds=60, current_time=now)
    blocked = rate_limiter.hit(
        "refresh:127.0.0.1",
        max_requests=1,
        window_seconds=60,
        current_time=now + timedelta(seconds=1),
    )

    assert blocked.allowed is False
    assert blocked.remaining == 0
    assert blocked.retry_after_seconds == 59


def test_HitLiberaChaveRedisAposJanelaExpirar() -> None:
    rate_limiter = RedisRateLimiter(FakeRedisClient())
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    rate_limiter.hit("confirm:127.0.0.1", max_requests=1, window_seconds=60, current_time=now)
    allowed_after_window = rate_limiter.hit(
        "confirm:127.0.0.1",
        max_requests=1,
        window_seconds=60,
        current_time=now + timedelta(seconds=61),
    )

    assert allowed_after_window.allowed is True
    assert allowed_after_window.remaining == 0


def test_HitRedisIsolaChavesDiferentes() -> None:
    rate_limiter = RedisRateLimiter(FakeRedisClient())
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    rate_limiter.hit(
        "login:127.0.0.1:a@example.com",
        max_requests=1,
        window_seconds=60,
        current_time=now,
    )
    other_key = rate_limiter.hit(
        "login:127.0.0.1:b@example.com",
        max_requests=1,
        window_seconds=60,
        current_time=now,
    )

    assert other_key.allowed is True


def test_HitRedisUsaPrefixoSemAlterarChaveDeAplicacao() -> None:
    redis_client = FakeRedisClient()
    rate_limiter = RedisRateLimiter(redis_client)
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    rate_limiter.hit(
        "refresh:127.0.0.1:fingerprint",
        max_requests=1,
        window_seconds=60,
        current_time=now,
    )

    assert list(redis_client.hits_by_key) == [
        "auth-api:rate-limit:refresh:127.0.0.1:fingerprint"
    ]
