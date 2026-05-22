"""Rate limiter in-memory para desenvolvimento e testes."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta
from threading import RLock

from auth_api.domain.rate_limit import RateLimitResult


class InMemoryRateLimiter:
    """Rate limiter por janela deslizante armazenado em memoria."""

    def __init__(self) -> None:
        self._hits_by_key: dict[str, deque[datetime]] = defaultdict(deque)
        self._lock = RLock()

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
        window_start = now - timedelta(seconds=window_seconds)

        with self._lock:
            hits = self._hits_by_key[key]

            while hits and hits[0] <= window_start:
                hits.popleft()

            if len(hits) >= max_requests:
                retry_after = max(1, int((hits[0] + timedelta(seconds=window_seconds) - now).total_seconds()))

                return RateLimitResult(
                    allowed=False,
                    limit=max_requests,
                    remaining=0,
                    retry_after_seconds=retry_after,
                )

            hits.append(now)

            return RateLimitResult(
                allowed=True,
                limit=max_requests,
                remaining=max_requests - len(hits),
                retry_after_seconds=0,
            )

    def clear(self) -> None:
        """Remove contadores acumulados."""

        with self._lock:
            self._hits_by_key.clear()

