"""Nome da categoria: só os espaços das pontas saem; caractere de controle numa
ponta (tabulação, quebra de linha) é recusado, como o contrato pede."""

from __future__ import annotations

import pytest

from chat_api.domain.saved_messages import (
    CategoryNameProblem,
    InvalidCategoryNameError,
    normalize_category_name,
)


def test_espacos_das_pontas_saem() -> None:
    assert normalize_category_name("  Escalas  ") == "Escalas"


@pytest.mark.parametrize("name", ["\tEscalas", "Escalas\n", "\r\nEscalas", "Escalas\t "])
def test_controle_numa_ponta_e_recusado(name: str) -> None:
    with pytest.raises(InvalidCategoryNameError) as error:
        normalize_category_name(name)
    assert error.value.problem is CategoryNameProblem.CONTROL_CHARACTER
