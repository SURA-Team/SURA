"""Politica do bloqueio do login sobre a implementacao em memoria (SPEC-003, T006).

Cenarios da historia 1 do spec.md (US1-Cn) e regras do data-model.md, com relogio
controlado: 5 falhas consecutivas bloqueiam por 300 s; 900 s sem falha zeram a contagem;
a reserva com a contagem ja em 5 e recusada sem mudar o estado (R2).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from auth_api.domain.login_lockout import LoginReservationStatus
from auth_api.infrastructure.repositories.in_memory_login_lockout import (
    InMemoryLoginLockout,
)

FP = "f" * 64
OUTRO_FP = "e" * 64
INICIO = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)


class Relogio:
    def __init__(self) -> None:
        self.agora = INICIO

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += timedelta(seconds=segundos)


@pytest.fixture
def relogio() -> Relogio:
    return Relogio()


@pytest.fixture
def lockout(relogio: Relogio) -> InMemoryLoginLockout:
    return InMemoryLoginLockout(
        max_failures=5,
        duration_seconds=300,
        failure_window_seconds=900,
        notice_interval_seconds=3600,
        clock=relogio,
    )


def _falhar(lockout: InMemoryLoginLockout, vezes: int, user_id: str | None = "user-1"):
    resultado = None
    for _ in range(vezes):
        assert lockout.reserve(FP).allowed
        resultado = lockout.register_failure(FP, user_id)
    return resultado


def test_ReservasAbaixoDoLimiteSaoPermitidas(lockout: InMemoryLoginLockout) -> None:
    # US1-C1
    resultado = _falhar(lockout, 4)

    assert resultado is not None and not resultado.blocked
    reserva = lockout.reserve(FP)
    assert reserva.status is LoginReservationStatus.ALLOWED
    assert reserva.retry_after_seconds is None


def test_QuintaFalhaBloqueiaComOsSegundosRestantes(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    # US1-C2
    resultado = _falhar(lockout, 5)

    assert resultado is not None and resultado.blocked
    assert resultado.blocked_until == INICIO + timedelta(seconds=300)

    relogio.avancar(120)
    reserva = lockout.reserve(FP)
    assert reserva.status is LoginReservationStatus.BLOCKED
    assert reserva.retry_after_seconds == 180


def test_BloqueioTerminaEm300SegundosComContagemZerada(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    # US1-C4
    _falhar(lockout, 5)
    relogio.avancar(300)

    resultado = _falhar(lockout, 4)

    assert resultado is not None and not resultado.blocked


def test_SucessoZeraAContagem(lockout: InMemoryLoginLockout) -> None:
    # US1-C6
    _falhar(lockout, 4)
    assert lockout.reserve(FP).allowed
    lockout.register_success(FP)

    resultado = _falhar(lockout, 4)

    assert resultado is not None and not resultado.blocked


def test_900SegundosSemFalhaZeramAContagem(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    # US1-C7
    _falhar(lockout, 4)
    relogio.avancar(900)

    resultado = _falhar(lockout, 1)

    assert resultado is not None and not resultado.blocked
    assert not _falhar(lockout, 3).blocked


def test_ReservaComContagemEm5ERecusadaSemMudarOEstado(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    # R2: 5 vagas tomadas por tentativas em andamento.
    for _ in range(5):
        assert lockout.reserve(FP).allowed

    relogio.avancar(600)
    recusa = lockout.reserve(FP)
    assert recusa.status is LoginReservationStatus.EXCEEDED
    assert recusa.retry_after_seconds == 300

    # Recusas seguidas nao renovam a expiracao da contagem (900 s da ultima reserva).
    relogio.avancar(299)
    assert lockout.reserve(FP).status is LoginReservationStatus.EXCEEDED
    relogio.avancar(1)
    assert lockout.reserve(FP).allowed


def test_ReservaExcedidaNaoGravaBloqueio(lockout: InMemoryLoginLockout) -> None:
    for _ in range(5):
        lockout.reserve(FP)

    lockout.reserve(FP)

    lockout.release(FP)
    assert lockout.reserve(FP).allowed


def test_ReleaseDevolveAVaga(lockout: InMemoryLoginLockout) -> None:
    _falhar(lockout, 4)
    assert lockout.reserve(FP).allowed
    lockout.release(FP)

    # A vaga devolvida nao conta: ainda sao 4 falhas, e a proxima bloqueia.
    resultado = _falhar(lockout, 1)

    assert resultado is not None and resultado.blocked


def test_ReleaseSemContagemNaoFicaNegativo(lockout: InMemoryLoginLockout) -> None:
    lockout.release(FP)

    assert not _falhar(lockout, 4).blocked
    assert _falhar(lockout, 1).blocked


def test_ClearInformaSeHaviaBloqueio(lockout: InMemoryLoginLockout) -> None:
    assert lockout.clear(FP) is False

    _falhar(lockout, 5)

    assert lockout.clear(FP) is True
    assert lockout.reserve(FP).allowed
    # A marca de desbloqueio tambem e apagada: o desbloqueio ja foi pela redefinicao.
    assert lockout.reserve(FP).pending_unlock is None


def test_ClearZeraAContagem(lockout: InMemoryLoginLockout) -> None:
    _falhar(lockout, 4)

    assert lockout.clear(FP) is False

    assert not _falhar(lockout, 4).blocked


def test_MarcaDeDesbloqueioSoDepoisDoFimEUmaUnicaVez(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    _falhar(lockout, 5, user_id="user-1")

    relogio.avancar(299)
    assert lockout.reserve(FP).pending_unlock is None

    relogio.avancar(1)
    reserva = lockout.reserve(FP)
    assert reserva.allowed
    assert reserva.pending_unlock is not None
    assert reserva.pending_unlock.user_id == "user-1"
    assert reserva.pending_unlock.blocked_until == INICIO + timedelta(seconds=300)

    assert lockout.reserve(FP).pending_unlock is None


def test_MarcaDeDesbloqueioSemIdentidadeExistente(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    _falhar(lockout, 5, user_id=None)
    relogio.avancar(300)

    reserva = lockout.reserve(FP)

    assert reserva.pending_unlock is not None
    assert reserva.pending_unlock.user_id is None


def test_MarcaDeDesbloqueioDura24Horas(
    lockout: InMemoryLoginLockout, relogio: Relogio
) -> None:
    _falhar(lockout, 5)
    relogio.avancar(86_400)

    assert lockout.reserve(FP).pending_unlock is None


def test_ClaimNoticeUmaVezPorHora(lockout: InMemoryLoginLockout, relogio: Relogio) -> None:
    # US1-C11
    assert lockout.claim_notice(FP) is True
    assert lockout.claim_notice(FP) is False

    relogio.avancar(3599)
    assert lockout.claim_notice(FP) is False

    relogio.avancar(1)
    assert lockout.claim_notice(FP) is True


def test_IdentidadesSaoIndependentes(lockout: InMemoryLoginLockout) -> None:
    _falhar(lockout, 5)

    assert lockout.reserve(OUTRO_FP).allowed
    assert lockout.claim_notice(FP) is True
    assert lockout.claim_notice(OUTRO_FP) is True
