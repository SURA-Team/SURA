from __future__ import annotations

from org_api.domain.brazilian_states import (
    REGION_CENTER_WEST,
    REGION_NORTH,
    REGION_NORTHEAST,
    REGION_SOUTH,
    REGION_SOUTHEAST,
    find_state,
    list_states,
)


def test_ListStatesTemAs27UnidadesFederativasSemSiglaRepetida() -> None:
    codes = [state.code for state in list_states()]

    assert len(codes) == 27
    assert len(set(codes)) == 27


def test_FindStateRetornaNomeERegiaoDaSigla() -> None:
    state = find_state("PR")

    assert state is not None
    assert state.name == "Paraná"
    assert state.region == REGION_SOUTH


def test_FindStateIgnoraCaixaEEspacos() -> None:
    assert find_state(" sp ") == find_state("SP")


def test_FindStateRetornaNoneParaSiglaInexistente() -> None:
    assert find_state("XX") is None


def test_CadaRegiaoDoIbgeTemAQuantidadeDeUnidadesEsperada() -> None:
    by_region: dict[str, int] = {}
    for state in list_states():
        by_region[state.region] = by_region.get(state.region, 0) + 1

    assert by_region == {
        REGION_NORTH: 7,
        REGION_NORTHEAST: 9,
        REGION_CENTER_WEST: 4,
        REGION_SOUTHEAST: 4,
        REGION_SOUTH: 3,
    }
