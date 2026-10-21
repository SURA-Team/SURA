"""Unidades federativas do Brasil e a regiao derivada da sigla.

Usa as cinco grandes regioes do IBGE enquanto o vocabulario de `region` esta PENDENTE no contrato.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BrazilianState:
    """Unidade federativa com nome e regiao."""

    code: str
    name: str
    region: str


REGION_NORTH = "north"
REGION_NORTHEAST = "northeast"
REGION_CENTER_WEST = "center_west"
REGION_SOUTHEAST = "southeast"
REGION_SOUTH = "south"

_STATES: tuple[BrazilianState, ...] = (
    BrazilianState("AC", "Acre", REGION_NORTH),
    BrazilianState("AL", "Alagoas", REGION_NORTHEAST),
    BrazilianState("AP", "Amapá", REGION_NORTH),
    BrazilianState("AM", "Amazonas", REGION_NORTH),
    BrazilianState("BA", "Bahia", REGION_NORTHEAST),
    BrazilianState("CE", "Ceará", REGION_NORTHEAST),
    BrazilianState("DF", "Distrito Federal", REGION_CENTER_WEST),
    BrazilianState("ES", "Espírito Santo", REGION_SOUTHEAST),
    BrazilianState("GO", "Goiás", REGION_CENTER_WEST),
    BrazilianState("MA", "Maranhão", REGION_NORTHEAST),
    BrazilianState("MT", "Mato Grosso", REGION_CENTER_WEST),
    BrazilianState("MS", "Mato Grosso do Sul", REGION_CENTER_WEST),
    BrazilianState("MG", "Minas Gerais", REGION_SOUTHEAST),
    BrazilianState("PA", "Pará", REGION_NORTH),
    BrazilianState("PB", "Paraíba", REGION_NORTHEAST),
    BrazilianState("PR", "Paraná", REGION_SOUTH),
    BrazilianState("PE", "Pernambuco", REGION_NORTHEAST),
    BrazilianState("PI", "Piauí", REGION_NORTHEAST),
    BrazilianState("RJ", "Rio de Janeiro", REGION_SOUTHEAST),
    BrazilianState("RN", "Rio Grande do Norte", REGION_NORTHEAST),
    BrazilianState("RS", "Rio Grande do Sul", REGION_SOUTH),
    BrazilianState("RO", "Rondônia", REGION_NORTH),
    BrazilianState("RR", "Roraima", REGION_NORTH),
    BrazilianState("SC", "Santa Catarina", REGION_SOUTH),
    BrazilianState("SP", "São Paulo", REGION_SOUTHEAST),
    BrazilianState("SE", "Sergipe", REGION_NORTHEAST),
    BrazilianState("TO", "Tocantins", REGION_NORTH),
)

_STATES_BY_CODE = {state.code: state for state in _STATES}


def find_state(code: str) -> BrazilianState | None:
    """Retorna a unidade federativa da sigla informada, ou None quando inexistente."""

    return _STATES_BY_CODE.get(code.strip().upper())


def list_states() -> tuple[BrazilianState, ...]:
    """Retorna as 27 unidades federativas em ordem alfabetica de nome."""

    return _STATES


def states_of_region(region: str) -> tuple[str, ...]:
    """Devolve as siglas das unidades federativas da regiao informada, sem diferenciar caixa.

    Uma regiao desconhecida devolve uma tupla vazia, e a listagem por ela nao encontra
    nenhuma propriedade.
    """

    wanted = region.strip().casefold()

    return tuple(state.code for state in _STATES if state.region == wanted)
