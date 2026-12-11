"""Montagem do bloqueio do login pelo `RATE_LIMIT_BACKEND` (SPEC-003, T018)."""

from __future__ import annotations

from auth_api.api import dependencies
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)
from auth_api.settings import AuthSettings


def _zerar_singleton(monkeypatch) -> None:
    monkeypatch.setattr(dependencies, "_login_lockout", None)
    monkeypatch.setattr(dependencies, "_login_lockout_config", None)


def test_BackendMemoryUsaOBloqueioEmMemoria(monkeypatch) -> None:
    _zerar_singleton(monkeypatch)

    lockout = dependencies._get_or_create_login_lockout(AuthSettings(rate_limit_backend="memory"))

    assert isinstance(lockout, InMemoryLoginLockout)


def test_BackendRedisUsaOMesmoRedisDoLimite(monkeypatch) -> None:
    _zerar_singleton(monkeypatch)
    chamadas: list[tuple[str, dict]] = []
    redis_lockout = object()

    class FakeRedisLoginLockout:
        @classmethod
        def from_url(cls, redis_url: str, **kwargs):
            chamadas.append((redis_url, kwargs))
            return redis_lockout

    monkeypatch.setattr(dependencies, "RedisLoginLockout", FakeRedisLoginLockout)
    settings = AuthSettings(rate_limit_backend="redis", redis_url="redis://cache:6379/0")

    lockout = dependencies._get_or_create_login_lockout(settings)

    assert lockout is redis_lockout
    assert chamadas == [
        (
            "redis://cache:6379/0",
            {
                "max_failures": 5,
                "duration_seconds": 300,
                "failure_window_seconds": 900,
                "notice_interval_seconds": 3600,
            },
        )
    ]


def test_MesmaConfiguracaoReaproveitaAInstancia(monkeypatch) -> None:
    _zerar_singleton(monkeypatch)
    settings = AuthSettings(rate_limit_backend="memory")

    primeiro = dependencies._get_or_create_login_lockout(settings)

    assert dependencies._get_or_create_login_lockout(settings) is primeiro
