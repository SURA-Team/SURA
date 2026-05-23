from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories import InMemoryRateLimiter
from auth_api.settings import AuthSettings


def test_GetRateLimiterUsaInMemoryQuandoBackendForMemory(monkeypatch) -> None:
    _reset_rate_limiter_singleton(monkeypatch)
    monkeypatch.setattr(
        dependencies,
        "get_auth_settings",
        lambda: AuthSettings(rate_limit_backend="memory"),
    )

    rate_limiter = dependencies.get_rate_limiter()

    assert isinstance(rate_limiter, InMemoryRateLimiter)


def test_GetRateLimiterUsaRedisQuandoBackendForRedis(monkeypatch) -> None:
    _reset_rate_limiter_singleton(monkeypatch)
    redis_rate_limiter = object()
    calls: list[str] = []

    class FakeRedisRateLimiter:
        @classmethod
        def from_url(cls, redis_url: str):
            calls.append(redis_url)

            return redis_rate_limiter

    monkeypatch.setattr(dependencies, "RedisRateLimiter", FakeRedisRateLimiter)
    monkeypatch.setattr(
        dependencies,
        "get_auth_settings",
        lambda: AuthSettings(
            rate_limit_backend="redis",
            redis_url="redis://redis:6379/0",
        ),
    )

    first = dependencies.get_rate_limiter()
    second = dependencies.get_rate_limiter()

    assert first is redis_rate_limiter
    assert second is redis_rate_limiter
    assert calls == ["redis://redis:6379/0"]


def test_GetRateLimiterRecriaInstanciaQuandoBackendMuda(monkeypatch) -> None:
    _reset_rate_limiter_singleton(monkeypatch)
    current_settings = AuthSettings(rate_limit_backend="memory")
    redis_rate_limiter = object()

    class FakeRedisRateLimiter:
        @classmethod
        def from_url(cls, redis_url: str):
            del redis_url

            return redis_rate_limiter

    monkeypatch.setattr(dependencies, "RedisRateLimiter", FakeRedisRateLimiter)
    monkeypatch.setattr(dependencies, "get_auth_settings", lambda: current_settings)

    memory_limiter = dependencies.get_rate_limiter()
    current_settings = AuthSettings(rate_limit_backend="redis")
    redis_limiter = dependencies.get_rate_limiter()

    assert isinstance(memory_limiter, InMemoryRateLimiter)
    assert redis_limiter is redis_rate_limiter


def _reset_rate_limiter_singleton(monkeypatch) -> None:
    monkeypatch.setattr(dependencies, "_rate_limiter", None)
    monkeypatch.setattr(dependencies, "_rate_limiter_config", None)
