from __future__ import annotations

from datetime import UTC, datetime, timedelta

from auth_api.infrastructure.repositories import InMemoryRateLimiter


def test_HitPermiteRequisicoesDentroDoLimite() -> None:
    rate_limiter = InMemoryRateLimiter()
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


def test_HitBloqueiaQuandoLimiteEExcedido() -> None:
    rate_limiter = InMemoryRateLimiter()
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


def test_HitLiberaChaveAposJanelaExpirar() -> None:
    rate_limiter = InMemoryRateLimiter()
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


def test_HitIsolaChavesDiferentes() -> None:
    rate_limiter = InMemoryRateLimiter()
    now = datetime(2026, 5, 22, 10, 0, tzinfo=UTC)

    rate_limiter.hit("login:127.0.0.1:a@example.com", max_requests=1, window_seconds=60, current_time=now)
    other_key = rate_limiter.hit(
        "login:127.0.0.1:b@example.com",
        max_requests=1,
        window_seconds=60,
        current_time=now,
    )

    assert other_key.allowed is True

