"""Modelos de rate limit do auth-api."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RateLimitResult:
    """Resultado de uma tentativa contabilizada no rate limiter."""

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int

