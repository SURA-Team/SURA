"""Erros do cliente Redis viram `LoginLockoutUnavailableError` (SPEC-003, T016; FR-006)."""

from __future__ import annotations

from typing import Any

import pytest

from auth_api.application.ports.login_lockout import LoginLockoutUnavailableError
from auth_api.infrastructure.repositories.redis_login_lockout import RedisLoginLockout

FP = "b" * 64


class ClienteForaDoAr:
    def __getattr__(self, nome: str) -> Any:
        def falhar(*args: Any, **kwargs: Any) -> Any:
            raise ConnectionError("redis fora do ar")

        return falhar


@pytest.mark.parametrize(
    ("operacao", "argumentos"),
    [
        ("reserve", (FP,)),
        ("register_failure", (FP, "user-1")),
        ("register_success", (FP,)),
        ("release", (FP,)),
        ("clear", (FP,)),
        ("claim_notice", (FP,)),
    ],
)
def test_ErroDoClienteViraIndisponivel(operacao: str, argumentos: tuple[Any, ...]) -> None:
    lockout = RedisLoginLockout(
        ClienteForaDoAr(),
        max_failures=5,
        duration_seconds=300,
        failure_window_seconds=900,
        notice_interval_seconds=3600,
    )

    with pytest.raises(LoginLockoutUnavailableError) as erro:
        getattr(lockout, operacao)(*argumentos)

    # A mensagem nao leva a chave nem a impressao digital.
    assert FP not in str(erro.value)
