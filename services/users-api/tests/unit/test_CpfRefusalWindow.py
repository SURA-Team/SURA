"""Janela do limite de recusas por CPF em uso (ADR-057, SPEC-017, T022)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from users_api.domain.cpf_refusal_window import CpfRefusalWindow

START = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def _refused(times: int, now: datetime = START) -> CpfRefusalWindow:
    window = CpfRefusalWindow()
    for _ in range(times):
        window = window.register_refusal(now)
    return window


def test_JanelaVaziaNaoBloqueia() -> None:
    assert CpfRefusalWindow().is_blocked(START) is False


def test_PrimeiraRecusaAbreAJanela() -> None:
    assert _refused(1) == CpfRefusalWindow(count=1, started_at=START)


def test_RecusasDentroDaJanelaMantemOInicio() -> None:
    window = _refused(1).register_refusal(START + timedelta(hours=3))

    assert window == CpfRefusalWindow(count=2, started_at=START)


def test_QuintaRecusaAindaFoiRespondidaE_SextaChamadaEBloqueada() -> None:
    # Com 4 recusas, a 5a chamada ainda consulta o CPF (e recebe o 409).
    assert _refused(4).is_blocked(START) is False
    # Contada a 5a recusa, a 6a chamada e bloqueada.
    assert _refused(5).is_blocked(START + timedelta(minutes=1)) is True


def test_BloqueioVaiAteCompletar24HorasDaPrimeiraRecusa() -> None:
    window = _refused(5)

    assert window.is_blocked(START + timedelta(hours=24) - timedelta(seconds=1)) is True
    assert window.is_blocked(START + timedelta(hours=24)) is False


def test_RetryAfterEmSegundosArredondadoParaCima() -> None:
    window = _refused(5)

    assert window.retry_after_seconds(START + timedelta(hours=1)) == 23 * 3600
    assert window.retry_after_seconds(START + timedelta(hours=1, milliseconds=500)) == 23 * 3600
    assert window.retry_after_seconds(START + timedelta(hours=24, microseconds=-1)) == 1


def test_RecusaComJanelaVencidaAbreOutra() -> None:
    later = START + timedelta(hours=24)

    assert _refused(5).register_refusal(later) == CpfRefusalWindow(count=1, started_at=later)
