from __future__ import annotations

import pytest

from org_api.infrastructure.clients.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
)


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def test_CircuitoAbreDepoisDeFalhasSeguidas() -> None:
    breaker = CircuitBreaker(failure_threshold=3, reset_timeout_seconds=30, clock=FakeClock())

    breaker.record_failure()
    breaker.record_failure()
    breaker.before_call()
    breaker.record_failure()

    assert breaker.is_open is True
    with pytest.raises(CircuitOpenError):
        breaker.before_call()


def test_SucessoZeraAsFalhasSeguidas() -> None:
    breaker = CircuitBreaker(failure_threshold=2, reset_timeout_seconds=30, clock=FakeClock())

    breaker.record_failure()
    breaker.record_success()
    breaker.record_failure()

    assert breaker.is_open is False


def test_CircuitoLiberaChamadaDeTesteDepoisDoTempoDeEspera() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30, clock=clock)
    breaker.record_failure()

    clock.now = 30.0
    breaker.before_call()
    breaker.record_success()

    assert breaker.is_open is False


def test_FalhaNaChamadaDeTesteReabreOCircuito() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30, clock=clock)
    breaker.record_failure()

    clock.now = 31.0
    breaker.before_call()
    breaker.record_failure()

    assert breaker.is_open is True


@pytest.mark.parametrize(("threshold", "timeout"), [(0, 30), (1, 0)])
def test_ConfiguracaoInvalidaERecusada(threshold: int, timeout: float) -> None:
    with pytest.raises(ValueError):
        CircuitBreaker(failure_threshold=threshold, reset_timeout_seconds=timeout)
