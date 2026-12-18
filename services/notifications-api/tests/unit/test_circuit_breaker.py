"""Circuit breaker dos clientes internos do notifications-api (SPEC-040, T003).

Copiado de `files-api/tests/unit/test_CircuitBreaker.py`; o circuit breaker e o mesmo.
"""

from __future__ import annotations

import pytest

from notifications_api.infrastructure.clients.circuit_breaker import (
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


def test_MeioAbertoLiberaUmaUnicaChamadaDeTesteEntreConcorrentes() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30, clock=clock)
    breaker.record_failure()

    clock.now = 30.0
    breaker.before_call()

    with pytest.raises(CircuitOpenError):
        breaker.before_call()
    with pytest.raises(CircuitOpenError):
        breaker.before_call()


def test_SucessoDaChamadaDeTesteLiberaAsChamadasSeguintes() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=1, reset_timeout_seconds=30, clock=clock)
    breaker.record_failure()

    clock.now = 30.0
    breaker.before_call()
    breaker.record_success()

    breaker.before_call()
    breaker.before_call()


def test_FalhaDaChamadaDeTesteReabrePorMaisUmPeriodo() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(failure_threshold=3, reset_timeout_seconds=30, clock=clock)
    for _ in range(3):
        breaker.record_failure()

    clock.now = 30.0
    breaker.before_call()
    breaker.record_failure()

    clock.now = 59.0
    with pytest.raises(CircuitOpenError):
        breaker.before_call()
    clock.now = 60.0
    breaker.before_call()
