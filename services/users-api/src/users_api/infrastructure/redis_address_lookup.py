"""Cache e limite da consulta de CEP no Redis (ADR-009, TASK-USER-016).

Valores decididos por Eduardo Kipper em 2026-10-22: 7 dias de cache, para o CEP
encontrado e para o nao encontrado, e 30 consultas por minuto por usuario.

As chaves levam o prefixo `users-api:`, para nao colidir com as da Auth API no mesmo Redis
do ambiente local. Qualquer erro do Redis vira o erro do port correspondente.
"""

from __future__ import annotations

import json
from typing import Any

from users_api.application.ports.address_lookup import (
    AddressCacheUnavailableError,
    CachedLookup,
    CachedLookupKind,
    LookupRateLimiterUnavailableError,
    RateLimitDecision,
)
from users_api.domain.address import Address

ADDRESS_CACHE_TTL_SECONDS = 7 * 24 * 60 * 60
LOOKUP_RATE_LIMIT_MAX_REQUESTS = 30
LOOKUP_RATE_LIMIT_WINDOW_SECONDS = 60
CACHE_KEY_PREFIX = "users-api:address-lookup:v1:"
RATE_LIMIT_KEY_PREFIX = "users-api:address-lookup:rate-limit:"
# O Redis fora do ar nao pode segurar a requisicao: timeout curto na conexao e na leitura.
REDIS_SOCKET_TIMEOUT_SECONDS = 1.0


def create_redis_client(redis_url: str) -> Any:
    """Cliente oficial redis-py, importado so quando a consulta de CEP e montada."""

    from redis import Redis

    return Redis.from_url(
        redis_url,
        decode_responses=True,
        socket_timeout=REDIS_SOCKET_TIMEOUT_SECONDS,
        socket_connect_timeout=REDIS_SOCKET_TIMEOUT_SECONDS,
    )


class RedisAddressCache:
    def __init__(self, redis_client: Any, ttl_seconds: int = ADDRESS_CACHE_TTL_SECONDS) -> None:
        self._redis = redis_client
        self._ttl_seconds = ttl_seconds

    def get(self, postal_code: str) -> CachedLookup | None:
        try:
            raw = self._redis.get(CACHE_KEY_PREFIX + postal_code)
        except Exception as exc:  # qualquer falha do Redis
            raise AddressCacheUnavailableError from exc

        if raw is None:
            return None

        try:
            return _decode(postal_code, raw)
        except (ValueError, KeyError, TypeError):
            # Entrada fora do formato (versao antiga ou corrompida): vale como ausente.
            return None

    def put(self, postal_code: str, result: CachedLookup) -> None:
        try:
            self._redis.set(CACHE_KEY_PREFIX + postal_code, _encode(result), ex=self._ttl_seconds)
        except Exception as exc:  # qualquer falha do Redis
            raise AddressCacheUnavailableError from exc


class RedisLookupRateLimiter:
    """Janela fixa por quem chama: a primeira consulta abre a janela de 60 segundos.

    `SET NX EX`, `INCR` e `TTL` vao numa transacao (MULTI/EXEC): a chave nunca fica sem
    validade, e a contagem e a mesma entre as instancias.
    """

    def __init__(
        self,
        redis_client: Any,
        max_requests: int = LOOKUP_RATE_LIMIT_MAX_REQUESTS,
        window_seconds: int = LOOKUP_RATE_LIMIT_WINDOW_SECONDS,
    ) -> None:
        self._redis = redis_client
        self._max_requests = max_requests
        self._window_seconds = window_seconds

    def hit(self, subject: str) -> RateLimitDecision:
        key = RATE_LIMIT_KEY_PREFIX + subject
        try:
            pipeline = self._redis.pipeline(transaction=True)
            pipeline.set(key, 0, ex=self._window_seconds, nx=True)
            pipeline.incr(key)
            pipeline.ttl(key)
            _, count, ttl = pipeline.execute()
        except Exception as exc:  # qualquer falha do Redis: fail closed
            raise LookupRateLimiterUnavailableError from exc

        if int(count) <= self._max_requests:
            return RateLimitDecision(allowed=True)

        ttl = int(ttl)
        return RateLimitDecision(
            allowed=False,
            retry_after_seconds=ttl if 0 < ttl <= self._window_seconds else self._window_seconds,
        )


def _encode(result: CachedLookup) -> str:
    if result.kind is CachedLookupKind.NOT_FOUND:
        return json.dumps({"kind": CachedLookupKind.NOT_FOUND.value})

    address = result.address
    if address is None:
        raise ValueError("resultado encontrado precisa do endereco.")

    return json.dumps(
        {
            "kind": CachedLookupKind.FOUND.value,
            "street": address.street,
            "district": address.district,
            "city": address.city,
            "state": address.state,
        },
        ensure_ascii=False,
    )


def _decode(postal_code: str, raw: str) -> CachedLookup:
    payload = json.loads(raw)
    kind = CachedLookupKind(payload["kind"])
    if kind is CachedLookupKind.NOT_FOUND:
        return CachedLookup(kind)

    fields = [payload[name] for name in ("street", "district", "city", "state")]
    if not all(isinstance(value, str) for value in fields):
        raise TypeError("campos do endereco devem ser texto.")
    street, district, city, state = fields

    return CachedLookup(
        kind,
        Address(postal_code=postal_code, street=street, district=district, city=city, state=state),
    )
