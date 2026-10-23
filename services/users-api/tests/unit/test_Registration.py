"""Validacao do CPF do autocadastro (TASK-USER-021, FEAT-USER-013)."""

from __future__ import annotations

import pytest

from users_api.domain.registration import is_valid_cpf


@pytest.mark.parametrize("cpf", ["52998224725", "11144477735", "39053344705"])
def test_CpfComDigitosVerificadoresValidosEAceito(cpf: str) -> None:
    assert is_valid_cpf(cpf)


@pytest.mark.parametrize(
    "cpf",
    ["52998224724", "11144477736", "00000000000", "99999999999", "5299822472", "529982247250", "5299822472a"],
)
def test_CpfInvalidoRepetidoOuForaDoTamanhoERecusado(cpf: str) -> None:
    assert not is_valid_cpf(cpf)
