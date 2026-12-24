from __future__ import annotations

import pytest

from sura_common.contract_testing import (
    assert_matches_contract,
    implemented_paths,
    planned_operations,
)

READY = {"operationId": "listThings", "x-sura-status": "IMPLEMENTADO"}
ADJUSTING = {"operationId": "getThing", "x-sura-status": "AJUSTE_APROVADO"}
PLANNED = {"operationId": "createThing", "x-sura-status": "APROVADO_NAO_IMPLEMENTADO"}
PARAMETERS = [{"name": "thingId", "in": "path"}]
CONTRACT = {
    "paths": {
        "/things": {"get": READY, "post": PLANNED},
        "/things/{thingId}": {"parameters": PARAMETERS, "get": ADJUSTING},
        "/things/{thingId}/new": {"parameters": PARAMETERS, "put": PLANNED},
    }
}


def test_operacao_sem_codigo_sai_dos_caminhos() -> None:
    assert implemented_paths(CONTRACT) == {
        "/things": {"get": READY},
        "/things/{thingId}": {"parameters": PARAMETERS, "get": ADJUSTING},
    }


def test_operacoes_sem_codigo() -> None:
    assert planned_operations(CONTRACT) == {"createThing"}


@pytest.mark.parametrize(
    ("code", "declared"), [({"a"}, {"a", "b"}), ({"a", "b"}, {"a"}), (set(), {"a"})]
)
def test_sem_ajuste_codigo_e_contrato_sao_iguais(code: set[str], declared: set[str]) -> None:
    assert_matches_contract(["a", "b"], ("b", "a"), READY)
    with pytest.raises(AssertionError, match="AJUSTE_APROVADO"):
        assert_matches_contract(code, declared, READY, "getThing")


def test_em_ajuste_o_contrato_pode_ter_mais() -> None:
    assert_matches_contract({"a"}, {"a", "b"}, ADJUSTING)


def test_em_ajuste_o_codigo_nao_pode_ter_mais() -> None:
    with pytest.raises(AssertionError, match=r"getThing: .*so no codigo: \['c'\]"):
        assert_matches_contract({"a", "c"}, {"a", "b"}, ADJUSTING, "getThing")
