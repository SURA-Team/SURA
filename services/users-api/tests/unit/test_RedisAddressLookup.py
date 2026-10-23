"""Cache e limite da consulta de CEP no Redis, com um Redis simulado (TASK-USER-016).

O Redis real fica para o teste de integracao (lock do Docker): aqui so os comandos e as
chaves que o adaptador usa.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from users_api.application.ports.address_lookup import (
    AddressCacheUnavailableError,
    CachedLookup,
    CachedLookupKind,
    LookupRateLimiterUnavailableError,
)
from users_api.domain.address import Address
from users_api.infrastructure.redis_address_lookup import (
    ADDRESS_CACHE_TTL_SECONDS,
    LOOKUP_RATE_LIMIT_MAX_REQUESTS,
    LOOKUP_RATE_LIMIT_WINDOW_SECONDS,
    RedisAddressCache,
    RedisLookupRateLimiter,
)

ADDRESS = Address("80010000", "Rua XV de Novembro", "Centro", "Curitiba", "PR")


class FakeRedis:
    """So os comandos usados, com a validade guardada e nao contada no relogio."""

    def __init__(self, failing: bool = False) -> None:
        self.values: dict[str, Any] = {}
        self.ttls: dict[str, int] = {}
        self.failing = failing

    def _check(self) -> None:
        if self.failing:
            raise ConnectionError("Redis fora do ar")

    def get(self, key: str) -> Any:
        self._check()
        return self.values.get(key)

    def set(self, key: str, value: Any, ex: int | None = None, nx: bool = False) -> bool:
        self._check()
        if nx and key in self.values:
            return False
        self.values[key] = value
        if ex is not None:
            self.ttls[key] = ex
        return True

    def incr(self, key: str) -> int:
        self._check()
        self.values[key] = int(self.values.get(key, 0)) + 1
        return self.values[key]

    def ttl(self, key: str) -> int:
        self._check()
        return self.ttls.get(key, -1)

    def pipeline(self, transaction: bool = True) -> FakePipeline:
        assert transaction
        return FakePipeline(self)


class FakePipeline:
    def __init__(self, redis: FakeRedis) -> None:
        self._redis = redis
        self._commands: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []

    def set(self, *args: Any, **kwargs: Any) -> None:
        self._commands.append(("set", args, kwargs))

    def incr(self, *args: Any, **kwargs: Any) -> None:
        self._commands.append(("incr", args, kwargs))

    def ttl(self, *args: Any, **kwargs: Any) -> None:
        self._commands.append(("ttl", args, kwargs))

    def execute(self) -> list[Any]:
        self._redis._check()
        return [getattr(self._redis, name)(*args, **kwargs) for name, args, kwargs in self._commands]


def test_ValoresDecididosEm20261022() -> None:
    assert ADDRESS_CACHE_TTL_SECONDS == 604_800
    assert LOOKUP_RATE_LIMIT_MAX_REQUESTS == 30
    assert LOOKUP_RATE_LIMIT_WINDOW_SECONDS == 60


def test_CacheGuardaEncontradoPorSeteDias() -> None:
    redis = FakeRedis()
    cache = RedisAddressCache(redis)

    cache.put("80010000", CachedLookup(CachedLookupKind.FOUND, ADDRESS))

    key = "users-api:address-lookup:v1:80010000"
    assert redis.ttls[key] == 604_800
    assert json.loads(redis.values[key]) == {
        "kind": "found",
        "street": "Rua XV de Novembro",
        "district": "Centro",
        "city": "Curitiba",
        "state": "PR",
    }
    assert cache.get("80010000") == CachedLookup(CachedLookupKind.FOUND, ADDRESS)


def test_CacheGuardaNaoEncontradoPorSeteDias() -> None:
    redis = FakeRedis()
    cache = RedisAddressCache(redis)

    cache.put("99999999", CachedLookup(CachedLookupKind.NOT_FOUND))

    assert redis.ttls["users-api:address-lookup:v1:99999999"] == 604_800
    assert cache.get("99999999") == CachedLookup(CachedLookupKind.NOT_FOUND)


def test_SemEntradaOuEntradaInvalidaEhAusente() -> None:
    redis = FakeRedis()
    cache = RedisAddressCache(redis)
    redis.values["users-api:address-lookup:v1:80010000"] = "{nao-e-json"
    redis.values["users-api:address-lookup:v1:80020000"] = json.dumps({"kind": "outro"})

    assert cache.get("80000000") is None
    assert cache.get("80010000") is None
    assert cache.get("80020000") is None


def test_CacheForaDoArViraErroDoPort() -> None:
    cache = RedisAddressCache(FakeRedis(failing=True))

    with pytest.raises(AddressCacheUnavailableError):
        cache.get("80010000")
    with pytest.raises(AddressCacheUnavailableError):
        cache.put("80010000", CachedLookup(CachedLookupKind.NOT_FOUND))


def test_LimitePermite30PorJanelaERecusaA31() -> None:
    redis = FakeRedis()
    limiter = RedisLookupRateLimiter(redis)

    decisions = [limiter.hit("user:u1") for _ in range(31)]

    assert all(decision.allowed for decision in decisions[:30])
    assert not decisions[30].allowed
    assert decisions[30].retry_after_seconds == 60
    key = "users-api:address-lookup:rate-limit:user:u1"
    assert redis.ttls[key] == 60
    # Outro usuario tem a propria contagem.
    assert limiter.hit("user:u2").allowed


def test_RetryAfterSemValidadeUsaAJanela() -> None:
    redis = FakeRedis()
    limiter = RedisLookupRateLimiter(redis, max_requests=1)
    limiter.hit("user:u1")
    redis.ttls.clear()

    decision = limiter.hit("user:u1")

    assert not decision.allowed
    assert decision.retry_after_seconds == 60


def test_LimitadorForaDoArViraErroDoPort() -> None:
    limiter = RedisLookupRateLimiter(FakeRedis(failing=True))

    with pytest.raises(LookupRateLimiterUnavailableError):
        limiter.hit("user:u1")
