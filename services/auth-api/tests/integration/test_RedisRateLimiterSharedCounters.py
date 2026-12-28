"""Contadores do limite compartilhados entre instancias da Auth API (SPEC-003, US4, T033).

Roda so com AUTH_TEST_REDIS_URL (veja conftest.py).
"""

from __future__ import annotations

import os
from typing import Any

from auth_api.infrastructure.repositories.redis_rate_limiter import RedisRateLimiter

CHAVE = "refresh:203.0.113.7:abcdef0123456789"
LIMITE = 10
JANELA = 60


def _outro_cliente() -> Any:
    from redis import Redis

    return Redis.from_url(os.environ["AUTH_TEST_REDIS_URL"], decode_responses=True)


def _permitidas(limiters: list[RedisRateLimiter], total: int) -> list[bool]:
    return [
        limiters[indice % len(limiters)]
        .hit(CHAVE, max_requests=LIMITE, window_seconds=JANELA)
        .allowed
        for indice in range(total)
    ]


def test_DuasInstanciasAtingemOLimiteNoMesmoNumeroQueUma(redis_client: Any) -> None:
    uma = _permitidas([RedisRateLimiter(redis_client)], LIMITE + 1)
    redis_client.delete(*redis_client.keys("auth-api:*"))

    duas = _permitidas([RedisRateLimiter(redis_client), RedisRateLimiter(_outro_cliente())], LIMITE + 1)

    assert uma == duas == [True] * LIMITE + [False]


def test_ContagemNaoReiniciaAoTrocarDeInstancia(redis_client: Any) -> None:
    primeira = RedisRateLimiter(redis_client)
    segunda = RedisRateLimiter(_outro_cliente())

    for _ in range(LIMITE):
        assert primeira.hit(CHAVE, max_requests=LIMITE, window_seconds=JANELA).allowed

    assert not segunda.hit(CHAVE, max_requests=LIMITE, window_seconds=JANELA).allowed
