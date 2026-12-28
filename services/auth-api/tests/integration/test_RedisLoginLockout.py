"""Scripts Lua do bloqueio do login contra um Redis de verdade (SPEC-003, T007; R2, R10).

Rodam so com AUTH_TEST_REDIS_URL (veja conftest.py). Provam a atomicidade entre
instancias e sob concorrencia (US1-C3, SC-002) e as expiracoes do data-model.md.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import pytest

from auth_api.domain.login_lockout import LoginReservationStatus
from auth_api.infrastructure.repositories.redis_login_lockout import RedisLoginLockout

FP = "a" * 64
EMAIL = "ana@sura.local"


def _lockout(client: Any) -> RedisLoginLockout:
    return RedisLoginLockout(
        client,
        max_failures=5,
        duration_seconds=300,
        failure_window_seconds=900,
        notice_interval_seconds=3600,
    )


def _outro_cliente() -> Any:
    from redis import Redis

    return Redis.from_url(os.environ["AUTH_TEST_REDIS_URL"], decode_responses=True)


def test_DuasInstanciasAlternandoBloqueiamNaQuintaFalha(redis_client: Any) -> None:
    # US1-C3, SC-002: o mesmo numero de falhas com uma ou duas instancias.
    outro = _outro_cliente()
    instancias = [_lockout(redis_client), _lockout(outro)]

    try:
        for tentativa in range(5):
            instancia = instancias[tentativa % 2]
            assert instancia.reserve(FP).allowed
            resultado = instancia.register_failure(FP, "user-1")
            assert resultado.blocked is (tentativa == 4)

        assert instancias[1].reserve(FP).status is LoginReservationStatus.BLOCKED
    finally:
        outro.close()


def test_ReservasSimultaneasNuncaPassamDe5(redis_client: Any) -> None:
    lockout = _lockout(redis_client)

    with ThreadPoolExecutor(max_workers=20) as executor:
        reservas = list(executor.map(lambda _: lockout.reserve(FP), range(20)))

    permitidas = [reserva for reserva in reservas if reserva.allowed]
    assert len(permitidas) == 5
    assert all(
        reserva.status is LoginReservationStatus.EXCEEDED
        for reserva in reservas
        if not reserva.allowed
    )
    assert int(redis_client.get(f"auth-api:login-failures:{FP}")) == 5


def test_ReservaExcedidaNaoRenovaAExpiracaoDaContagem(redis_client: Any) -> None:
    lockout = _lockout(redis_client)
    chave = f"auth-api:login-failures:{FP}"

    for _ in range(5):
        lockout.reserve(FP)
    redis_client.expire(chave, 2)

    assert lockout.reserve(FP).status is LoginReservationStatus.EXCEEDED
    assert redis_client.ttl(chave) <= 2
    assert int(redis_client.get(chave)) == 5


def test_ExpiracoesDasChavesSeguemODataModel(redis_client: Any) -> None:
    lockout = _lockout(redis_client)

    assert lockout.reserve(FP).allowed
    assert 899 <= redis_client.ttl(f"auth-api:login-failures:{FP}") <= 900

    for _ in range(4):
        lockout.register_failure(FP, "user-1")
        lockout.reserve(FP)
    resultado = lockout.register_failure(FP, "user-1")
    assert resultado.blocked

    assert redis_client.exists(f"auth-api:login-failures:{FP}") == 0
    assert 299 <= redis_client.ttl(f"auth-api:login-lock:{FP}") <= 300
    assert 86_399 <= redis_client.ttl(f"auth-api:login-lock-audit:{FP}") <= 86_400

    assert lockout.claim_notice(FP) is True
    assert 3599 <= redis_client.ttl(f"auth-api:login-lock-notice:{FP}") <= 3600
    assert lockout.claim_notice(FP) is False


def test_MarcaDeDesbloqueioVoltaUmaVezDepoisDoFim(redis_client: Any) -> None:
    lockout = _lockout(redis_client)
    for _ in range(5):
        lockout.reserve(FP)
        lockout.register_failure(FP, "user-1")

    # Simula o fim do bloqueio sem esperar 300 s.
    redis_client.delete(f"auth-api:login-lock:{FP}")

    reserva = lockout.reserve(FP)
    assert reserva.allowed
    assert reserva.pending_unlock is not None
    assert reserva.pending_unlock.user_id == "user-1"
    assert lockout.reserve(FP).pending_unlock is None


def test_ClearApagaBloqueioContagemEMarca(redis_client: Any) -> None:
    lockout = _lockout(redis_client)
    for _ in range(5):
        lockout.reserve(FP)
        lockout.register_failure(FP, None)

    assert lockout.clear(FP) is True
    assert lockout.clear(FP) is False
    assert list(redis_client.scan_iter(match=f"auth-api:login-lock*:{FP}")) == []


def test_NenhumaChaveContemOEmail(redis_client: Any) -> None:
    from auth_api.domain.email_fingerprint import email_fingerprint

    lockout = _lockout(redis_client)
    fp = email_fingerprint(EMAIL)
    for _ in range(5):
        lockout.reserve(fp)
        lockout.register_failure(fp, "user-1")
    lockout.claim_notice(fp)

    chaves = list(redis_client.scan_iter(match="auth-api:*"))
    assert chaves
    for chave in chaves:
        assert "ana" not in chave and "sura.local" not in chave
        if redis_client.type(chave) == "string":
            assert "sura.local" not in (redis_client.get(chave) or "")


@pytest.mark.parametrize("operacao", ["reserve", "register_success", "release", "clear"])
def test_ClienteForaDoArViraIndisponivel(operacao: str) -> None:
    if not os.environ.get("AUTH_TEST_REDIS_URL"):
        pytest.skip("Defina AUTH_TEST_REDIS_URL para rodar contra um Redis de verdade.")

    from redis import Redis

    from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError

    fora = Redis.from_url("redis://127.0.0.1:1/0", socket_connect_timeout=0.2)
    lockout = _lockout(fora)

    with pytest.raises(LoginLockoutUnavailableError):
        getattr(lockout, operacao)(FP)
