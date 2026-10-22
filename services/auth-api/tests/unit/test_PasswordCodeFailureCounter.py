"""Contador de codigos errados por e-mail (TASK-AUTH-027, revisao do SURA-Team/SURA#99)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import pytest

from auth_api.application.ports.password_code_failure_counter import (
    PasswordCodeFailureCounterUnavailableError,
)
from auth_api.infrastructure.repositories import (
    InMemoryPasswordCodeFailureCounter,
    RedisPasswordCodeFailureCounter,
)


@dataclass
class MutableClock:
    CurrentTime: datetime

    def __call__(self) -> datetime:
        return self.CurrentTime


def test_InMemoryContaErrosDentroDaJanelaEZeraNoReset() -> None:
    clock = MutableClock(datetime(2026, 10, 22, 10, 0, tzinfo=UTC))
    counter = InMemoryPasswordCodeFailureCounter(clock=clock)

    assert [counter.record_failure("k", window_seconds=600) for _ in range(3)] == [1, 2, 3]
    assert counter.failures("outra") == 0

    clock.CurrentTime += timedelta(seconds=599)
    assert counter.failures("k") == 3
    clock.CurrentTime += timedelta(seconds=1)
    assert counter.failures("k") == 0

    counter.record_failure("k", window_seconds=600)
    counter.reset("k")
    assert counter.failures("k") == 0


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.expirations: dict[str, int] = {}

    def get(self, key: str):
        return self.values.get(key)

    def eval(self, script: str, numkeys: int, key: str, window_seconds: int) -> int:
        del script, numkeys
        self.values[key] = self.values.get(key, 0) + 1
        self.expirations.setdefault(key, window_seconds)
        return self.values[key]

    def delete(self, key: str) -> None:
        self.values.pop(key, None)
        self.expirations.pop(key, None)


def test_RedisUsaChaveComPrefixoEExpiraNoPrimeiroErro() -> None:
    client = FakeRedis()
    counter = RedisPasswordCodeFailureCounter(client)

    counter.record_failure("fingerprint", window_seconds=600)
    counter.record_failure("fingerprint", window_seconds=600)

    assert counter.failures("fingerprint") == 2
    assert client.expirations == {"auth-api:password-code-failures:fingerprint": 600}
    counter.reset("fingerprint")
    assert counter.failures("fingerprint") == 0


class BrokenRedis:
    def get(self, key: str):
        raise ConnectionError("redis fora do ar")

    eval = delete = get


@pytest.mark.parametrize(
    "call",
    [
        lambda c: c.failures("k"),
        lambda c: c.record_failure("k", window_seconds=600),
        lambda c: c.reset("k"),
    ],
    ids=["failures", "record_failure", "reset"],
)
def test_RedisIndisponivelFalhaFechado(call) -> None:
    with pytest.raises(PasswordCodeFailureCounterUnavailableError):
        call(RedisPasswordCodeFailureCounter(BrokenRedis()))
