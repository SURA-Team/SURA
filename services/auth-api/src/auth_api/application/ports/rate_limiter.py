"""Port de rate limiter."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from auth_api.domain.rate_limit import RateLimitResult


class RateLimiter(Protocol):
    """Contrato minimo para limitar tentativas por chave e janela."""

    def hit(
        self,
        key: str,
        *,
        max_requests: int,
        window_seconds: int,
        current_time: datetime | None = None,
    ) -> RateLimitResult: ...

